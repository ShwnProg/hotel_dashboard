# Execute application SQL against an offline copy of the original INSERT data.
# Run: python -m unittest discover -s tests -v
import unittest
import pandas as pd
from snapshot_audit import ROOT, build_snapshot, audit
from queries import (
    FILTER_OPTIONS, booking_outcomes_query, group_query, kpi_query, monthly_query,
    property_performance_queries, revenue_by_stay_length_query, revenue_performance_query,
    stay_relationship_query, where_clause,
)
from analytics import (
    booking_outcome_shares, meal_plan_shares, month_labels, period_totals,
    percent, property_summary, rates, ratio,
)


class AnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = build_snapshot()
        cls.filters = {'start':20240101,'end':20241230}
        cls.raw = pd.read_csv(ROOT / 'source' / 'raw_booking.csv')
        cls.raw['Booking_Date'] = pd.to_datetime(cls.raw['Booking_Date'], format='%m/%d/%Y')

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def run_sql(self, pair):
        sql, args = pair
        return pd.read_sql_query(sql.replace('%s','?'), self.db, params=args)

    def test_booking_totals(self):
        b = self.run_sql(kpi_query('booking',self.filters)).iloc[0]
        self.assertEqual((b.bookings,b.canceled,b.no_show,b.check_in,b.revenue,b.check_in_revenue),(10000,1559,272,8169,591091140,584087760))
        self.assertEqual(b.bookings,b.canceled+b.no_show+b.check_in)
        self.assertEqual(percent(b.canceled,b.bookings),'15.59%')

    def test_stay_totals(self):
        s = self.run_sql(kpi_query('stay',self.filters)).iloc[0]
        self.assertEqual((s.stays,s.guests,s.nights,s.room_nights),(8169,18169,27189,36636))

    def test_all_chart_queries_reconcile(self):
        cases={'booking':{'bookings':['Status','Channel','Hotel type','City','Customer type','Lead time','Payment','Property'],'revenue':['Hotel type','City','Room type','Channel','Status','Property']},'stay':{'stays':['Room type','Scheduled nights','Meal plan','Weekend nights','City','Property']}}
        totals={'bookings':10000,'revenue':591091140,'stays':8169}
        for fact,measures in cases.items():
            for measure,categories in measures.items():
                for cat in categories:
                    with self.subTest(fact=fact,measure=measure,category=cat):
                        frame=self.run_sql(group_query(fact,cat,measure,self.filters))
                        self.assertEqual(frame.value.sum(),totals[measure])
        result=self.run_sql(group_query('booking','Channel','cancellation_rate',self.filters))
        self.assertTrue(result.value.between(0,100).all())

    def test_monthly_roles(self):
        for fact,measure,total,arrival in [('booking','bookings',10000,False),('booking','revenue',591091140,False),('stay','stays',8169,True)]:
            result=month_labels(self.run_sql(monthly_query(fact,measure,self.filters,arrival)))
            self.assertEqual(result.value.sum(),total)
            self.assertTrue(result.month_label.is_monotonic_increasing)
            if arrival:
                self.assertEqual(result.year.max(),2025)

    def test_filters_against_raw(self):
        f={'start':20240101,'end':20240331,'City':'Goa','Room type':'Suite'}
        result=self.run_sql(kpi_query('booking',f)).iloc[0]
        expected=self.db.execute("SELECT COUNT(*),SUM(revenue) FROM stg_booking WHERE booking_date BETWEEN '2024-01-01' AND '2024-03-31' AND city='Goa' AND room_type='Suite'").fetchone()
        self.assertEqual((result.bookings,result.revenue),expected)
        for name,(table,column) in FILTER_OPTIONS.items():
            option=self.db.execute(f'SELECT {column} FROM {table} LIMIT 1').fetchone()[0]
            f={**self.filters,name:option}
            b=self.run_sql(kpi_query('booking',f)).iloc[0]
            s=self.run_sql(kpi_query('stay',f)).iloc[0]
            self.assertEqual(b.check_in,s.stays)

    def test_empty_and_injection(self):
        filters={**self.filters,'City':"' OR 1=1 --"}
        sql,args=where_clause(filters)
        self.assertNotIn(filters['City'],sql)
        self.assertIn(filters['City'],args)
        result=self.run_sql(kpi_query('booking',filters)).iloc[0]
        self.assertEqual(result.bookings,0)
        self.assertIsNone(ratio(0,0))
        self.assertEqual(percent(0,0),'N/A')
        self.assertTrue(self.run_sql(group_query('booking','Status','bookings',filters)).empty)

    def test_etl_reconciliation(self):
        result=audit()
        self.assertEqual(result['counts'],{'csv':10000,'raw':10000,'staging':10000,'booking':10000,'stay':8169})
        for name in ['csv_raw_differences','raw_stage_normalized_differences','foreign_errors','stage_booking_value_differences','stay_booking_value_differences','quality']:
            self.assertFalse(any(result[name].values()),name)
        self.assertTrue(result['stay_id_match'])
        self.assertTrue(result['stage_booking_id_match'])
        self.assertEqual(result['fact_duplicate_ids'],0)

    def test_lead_time_groups_and_outcomes(self):
        result = self.run_sql(booking_outcomes_query('Lead time', self.filters)).set_index('category')
        bands = pd.cut(self.raw['Lead_Time'], [-1, 7, 30, 60, float('inf')], labels=[1, 2, 3, 4])
        expected = pd.crosstab(bands, self.raw['Booking_Status'])
        for band in expected.index:
            counts = expected.loc[band]
            self.assertEqual(result.loc[band, 'bookings'], counts.sum())
            self.assertEqual(result.loc[band, 'canceled'], counts['Canceled'])
            self.assertAlmostEqual(
                rates(result['canceled'], result['bookings']).loc[band],
                100 * counts['Canceled'] / counts.sum(),
            )

    def test_filtered_month_channel_and_customer_outcomes(self):
        filters = {**self.filters, 'City': 'Goa', 'start': 20240401, 'end': 20240930}
        raw = self.raw[self.raw['City'].eq('Goa') & self.raw['Booking_Date'].between('2024-04-01', '2024-09-30')]
        expected_months = raw.groupby(raw['Booking_Date'].dt.month)['Booking_Status'].value_counts().unstack(fill_value=0)
        months = self.run_sql(booking_outcomes_query('Month', filters)).set_index('month')
        for month, row in expected_months.iterrows():
            self.assertEqual(list(months.loc[month, ['bookings', 'check_in', 'canceled']]),
                             [row.sum(), row['Check-In'], row['Canceled']])
        for group, raw_column in [('Channel', 'Booking_Channel'), ('Customer type', 'Customer_Type')]:
            with self.subTest(group=group):
                result = booking_outcome_shares(self.run_sql(booking_outcomes_query(group, filters)))
                for category, shares in result.groupby('category'):
                    self.assertAlmostEqual(shares['share'].sum(), 100)
                    counts = raw.loc[raw[raw_column].eq(category), 'Booking_Status'].value_counts()
                    for row in shares.itertuples():
                        self.assertEqual(row.outcome_count, counts.get(row.status, 0))
                        self.assertAlmostEqual(row.share, 100 * counts.get(row.status, 0) / counts.sum())

    def test_stay_relationships(self):
        selected = {**self.filters, 'Hotel type': 'City Hotel'}
        stays = self.raw[self.raw['Booking_Status'].eq('Check-In') & self.raw['Hotel_Type'].eq('City Hotel')]
        guest_counts = self.run_sql(stay_relationship_query('Guest count', selected)).set_index('guests')
        expected = stays.groupby('Total_Guests')['Nights_Stayed'].agg(['size', 'mean'])
        self.assertEqual(guest_counts['stays'].to_dict(), expected['size'].to_dict())
        for guests, average in expected['mean'].items():
            self.assertAlmostEqual(guest_counts.loc[guests, 'avg_nights'], average)
        room_types = self.run_sql(stay_relationship_query('Room type', selected)).set_index('category')
        for category, group in stays.groupby('Room_Type'):
            self.assertEqual(room_types.loc[category, 'stays'], len(group))
            self.assertAlmostEqual(room_types.loc[category, 'avg_nights'], group['Nights_Stayed'].mean())
            self.assertAlmostEqual(room_types.loc[category, 'avg_guests'], group['Total_Guests'].mean())
        customer_types = self.run_sql(stay_relationship_query('Customer type', selected)).set_index('category')
        meal_plans = meal_plan_shares(self.run_sql(stay_relationship_query('Meal plan', selected)))
        for category, group in stays.groupby('Customer_Type'):
            self.assertAlmostEqual(customer_types.loc[category, 'avg_nights'], group['Nights_Stayed'].mean())
            expected_shares = group['Meal_Plan'].value_counts(normalize=True) * 100
            actual = meal_plans[meal_plans['category'].eq(category)].set_index('meal_plan')
            self.assertEqual(set(actual.index), set(expected_shares.index))
            for plan, expected in expected_shares.items():
                self.assertAlmostEqual(actual.loc[plan, 'share'], expected)

    def test_revenue_calculations_by_room_channel_and_property(self):
        selected = {**self.filters, 'Customer type': 'Transient'}
        raw = self.raw[self.raw['Customer_Type'].eq('Transient')]
        for group, raw_column in [('Room type', 'Room_Type'), ('Channel', 'Booking_Channel')]:
            result = self.run_sql(revenue_performance_query(group, selected)).set_index('category')
            for category, bookings in raw.groupby(raw_column):
                check_ins = bookings[bookings['Booking_Status'].eq('Check-In')]
                row = result.loc[category]
                self.assertEqual(row['revenue'], bookings['Revenue'].sum())
                self.assertEqual(row['check_in_revenue'], check_ins['Revenue'].sum())
                self.assertAlmostEqual(row['avg_revenue'], bookings['Revenue'].mean())
                self.assertAlmostEqual(row['avg_check_in_revenue'], check_ins['Revenue'].mean())
        booking_sql, stay_sql = property_performance_queries(selected)
        summary = property_summary(self.run_sql(booking_sql), self.run_sql(stay_sql))
        self.assertTrue(summary['hotel_key'].is_unique)
        self.assertEqual(summary['revenue'].sum(), raw['Revenue'].sum())
        self.assertEqual(summary['stays'].sum(), raw['Booking_Status'].eq('Check-In').sum())
        for row in summary.itertuples():
            group = raw[raw['Hotel_Name'].eq(row.hotel) & raw['City'].eq(row.city)]
            self.assertEqual(row.bookings, len(group))
            self.assertEqual(row.stays, group['Booking_Status'].eq('Check-In').sum())
            self.assertAlmostEqual(row.cancellation_rate, 100 * group['Booking_Status'].eq('Canceled').mean())
            self.assertAlmostEqual(row.check_in_rate, 100 * group['Booking_Status'].eq('Check-In').mean())
            self.assertAlmostEqual(row.avg_revenue, group['Revenue'].mean())

    def test_revenue_by_stay_length_against_source(self):
        check_ins = self.raw[self.raw['Booking_Status'].eq('Check-In')]
        for filters, raw in [
            (self.filters, check_ins),
            ({**self.filters, 'City': 'Goa'}, check_ins[check_ins['City'].eq('Goa')]),
        ]:
            with self.subTest(filters=filters):
                result = self.run_sql(revenue_by_stay_length_query(filters)).set_index('stay_length')
                bands = pd.cut(raw['Nights_Stayed'], [-1, 1, 3, 7, float('inf')], labels=[1, 2, 3, 4])
                expected = raw.groupby(bands, observed=True)['Revenue'].agg(['count', 'sum', 'mean'])
                self.assertEqual(result.index.tolist(), expected.index.tolist())
                self.assertEqual(result['check_ins'].tolist(), expected['count'].tolist())
                self.assertEqual(result['revenue'].tolist(), expected['sum'].tolist())
                for band, average in expected['mean'].items():
                    self.assertAlmostEqual(result.loc[band, 'avg_revenue'], average)

    def test_relationship_empty_results(self):
        self.assertTrue(pd.isna(rates(pd.Series([0]), pd.Series([0])).iloc[0]))
        no_data = {**self.filters, 'City': 'Unavailable city'}
        self.assertTrue(self.run_sql(revenue_by_stay_length_query(no_data)).empty)
        self.assertTrue(booking_outcome_shares(self.run_sql(booking_outcomes_query('Channel', no_data))).empty)
        self.assertTrue(meal_plan_shares(self.run_sql(stay_relationship_query('Meal plan', no_data))).empty)
        booking_sql, stay_sql = property_performance_queries(no_data)
        self.assertTrue(property_summary(self.run_sql(booking_sql), self.run_sql(stay_sql)).empty)


    def test_olap_time_levels(self):
        data = self.run_sql(booking_outcomes_query('Month', self.filters))
        for level, counts in [
            ('Yearly', [10000]),
            ('Quarterly', [2575, 2441, 2554, 2430]),
            ('Monthly', [918,782,875,821,790,830,866,867,821,812,856,762]),
        ]:
            totals = period_totals(data, level, ['bookings', 'canceled'], self.filters)
            self.assertEqual(totals.bookings.tolist(), counts)
            self.assertEqual(totals.canceled.sum(), 1559)

    def test_status_slice_and_channel_pivot(self):
        sliced = {**self.filters, 'Status':'Canceled'}
        row = self.run_sql(kpi_query('booking', sliced)).iloc[0]
        self.assertEqual((row.bookings, row.canceled), (1559,1559))
        channels = self.run_sql(booking_outcomes_query('Channel', self.filters))
        self.assertEqual(channels[['check_in','canceled','no_show']].sum().tolist(), [8169,1559,272])
        self.assertTrue((channels.bookings == channels.check_in + channels.canceled + channels.no_show).all())

    def test_multi_dimension_dice(self):
        f = {**self.filters, 'end':20240331, 'City':['Goa','Mumbai'], 'Room type':['Suite','Deluxe']}
        rows = self.run_sql(group_query('booking','City and room','bookings',f))
        self.assertEqual(rows.bookings.tolist(),[102,55,159,56])
        self.assertEqual(self.run_sql(kpi_query('booking', f)).iloc[0].bookings,372)
        self.assertEqual(self.run_sql(kpi_query('stay', {**self.filters,'City':[]})).iloc[0].stays,8169)
        self.assertTrue(self.run_sql(group_query('booking','City and room','bookings',{**f,'City':['Missing']})).empty)

if __name__=='__main__':
    unittest.main()
