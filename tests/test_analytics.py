"""Execute application SQL against an offline copy of the original INSERT data.
Run: python -m unittest discover -s tests -v
"""
import unittest
import pandas as pd
from snapshot_audit import build_snapshot, audit
from queries import kpi_query, group_query, monthly_query, where_clause, FILTER_OPTIONS
from analytics import ratio, percent, month_labels


class AnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = build_snapshot()
        cls.filters = {'start':20240101,'end':20241230}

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

if __name__=='__main__':
    unittest.main()
