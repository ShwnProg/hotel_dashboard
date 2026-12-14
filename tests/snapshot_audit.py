# Offline audit: load only original INSERT values into temporary SQLite memory.
# SQLite is a test harness, NOT the production dashboard database.
from pathlib import Path
import re
import sqlite3
import json
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load_dump(connection, filename):
    text = (ROOT / 'source' / filename).read_text(encoding='utf-8')
    for table, body in re.findall(r'CREATE TABLE `([^`]+)` \((.*?)\n\) ENGINE=', text, re.S):
        columns = re.findall(r'^  `([^`]+)` ([a-z]+)', body, re.M)
        definitions = ', '.join(f'`{name}` {"TEXT" if typ in ("text", "varchar", "date") else "NUMERIC"}' for name, typ in columns)
        connection.execute(f'CREATE TABLE `{table}` ({definitions})')
    for line in text.splitlines():
        if line.startswith('INSERT INTO '):
            connection.execute(line.replace("\\'", "''"))
    connection.commit()


def build_snapshot():
    connection = sqlite3.connect(':memory:')
    for name in ('raw_hotel.sql','stg_hotel.sql','hotel_dw.sql'):
        load_dump(connection, name)
    return connection


def audit():
    con = build_snapshot()
    csv = pd.read_csv(ROOT / 'source/raw_booking.csv')
    raw = pd.read_sql_query('SELECT * FROM raw_booking', con)
    stage = pd.read_sql_query('SELECT * FROM stg_booking', con)
    book = pd.read_sql_query('SELECT * FROM fact_booking', con)
    stay = pd.read_sql_query('SELECT * FROM fact_stay', con)
    dates = ['Booking_Date','Check_In_Date','Check_Out_Date']
    normalized = csv.copy()
    for name in dates:
        normalized[name] = pd.to_datetime(normalized[name], format='%m/%d/%Y').dt.strftime('%Y-%m-%d')
    def compare(a,b):
        a=a.sort_values(a.columns[0]).reset_index(drop=True); b=b.sort_values(b.columns[0]).reset_index(drop=True)
        b.columns=a.columns
        return {name:int((a[name]!=b[name]).sum()) for name in a.columns if (a[name]!=b[name]).any()}
    status = dict(con.execute('SELECT s.booking_status, SUM(f.booking_count) FROM fact_booking f JOIN dim_booking_status s ON f.booking_status_key=s.booking_status_key GROUP BY s.booking_status'))
    foreign_errors={}
    ddl=(ROOT/'source/hotel_dw.sql').read_text()
    for table,body in re.findall(r'CREATE TABLE `([^`]+)` \((.*?)\n\) ENGINE=',ddl,re.S):
        for col,dim,pk in re.findall(r'FOREIGN KEY \(`([^`]+)`\) REFERENCES `([^`]+)` \(`([^`]+)`\)',body):
            n=con.execute(f'SELECT COUNT(*) FROM `{table}` f LEFT JOIN `{dim}` d ON f.`{col}`=d.`{pk}` WHERE d.`{pk}` IS NULL').fetchone()[0]
            foreign_errors[table+'.'+col]=n
    result={'counts':{'csv':len(csv),'raw':len(raw),'staging':len(stage),'booking':len(book),'stay':len(stay)},'columns':len(csv.columns),'missing':int(csv.isna().sum().sum()),'duplicates':int(csv.duplicated().sum()),'duplicate_ids':int(csv.Booking_ID.duplicated().sum()),'csv_raw_differences':compare(csv,raw),'raw_stage_normalized_differences':compare(normalized,stage),'date_ranges':{n:[str(pd.to_datetime(csv[n]).min().date()),str(pd.to_datetime(csv[n]).max().date())] for n in dates},'status':status,'revenue':int(book.source_revenue_amount.sum()),'check_in_revenue':int(book.loc[book.booking_status_key==2,'source_revenue_amount'].sum()),'guests':int(stay.recorded_total_guests.sum()),'nights':int(stay.scheduled_nights.sum()),'room_nights':int((stay.booked_rooms*stay.scheduled_nights).sum()),'stay_id_match':set(stay.booking_id)==set(book.loc[book.booking_status_key==2,'booking_id']),'fact_duplicate_ids':int(book.booking_id.duplicated().sum()+stay.booking_id.duplicated().sum()),'foreign_errors':foreign_errors,'dimension_counts':{t:con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for (t,) in con.execute("SELECT name FROM sqlite_master WHERE name LIKE 'dim_%'")},'quality':{'guest_sum_mismatch':int((csv.Adults+csv.Children!=csv.Total_Guests).sum()),'scheduled_nights_mismatch':int(((pd.to_datetime(csv.Check_Out_Date)-pd.to_datetime(csv.Check_In_Date)).dt.days!=csv.Nights_Stayed).sum()),'lead_time_mismatch':int(((pd.to_datetime(csv.Check_In_Date)-pd.to_datetime(csv.Booking_Date)).dt.days!=csv.Lead_Time).sum()),'occupancy_outside_0_100':int((~csv.Occupancy_Rate.between(0,100)).sum()),'rating_outside_0_5':int((~csv.Customer_Rating.between(0,5)).sum()),'nonpositive_rooms':int((csv.Number_of_Rooms<=0).sum())}}
    for model in ('scehma-design.mwb','scehma-design.mwb.bak'):
        with zipfile.ZipFile(ROOT/'source'/model) as z:
            xml=ET.fromstring(z.read('document.mwb.xml'))
        result[model]=[e.find("value[@key='name']").text for e in xml.iter('value') if e.get('struct-name')=='db.mysql.Table' and e.find("value[@key='name']") is not None]
    # Reconcile warehouse dimensions and source measures by the booking identifier.
    b=pd.read_sql_query('''SELECT f.*, h.hotel_name,h.hotel_type,h.city,r.room_type,c.booking_channel,u.customer_type,m.meal_plan,p.payment_method,s.booking_status FROM fact_booking f JOIN dim_hotel h USING(hotel_key) JOIN dim_room_type r USING(room_type_key) JOIN dim_booking_channel c USING(booking_channel_key) JOIN dim_customer_type u USING(customer_type_key) JOIN dim_meal_plan m USING(meal_plan_key) JOIN dim_payment_method p USING(payment_method_key) JOIN dim_booking_status s USING(booking_status_key)''',con).set_index('booking_id').sort_index()
    st=stage.set_index('booking_id').sort_index()
    mappings={'booked_rooms':'number_of_rooms','booked_adults':'adults','booked_children':'children','booked_total_guests':'total_guests','scheduled_nights':'nights_stayed','scheduled_weekend_nights':'weekend_nights','source_discount_value':'discount_pct','source_extra_service_charges':'extra_service_charges','source_tax_amount':'taxes','source_revenue_amount':'revenue','source_occupancy_rate':'occupancy_rate','source_customer_rating':'customer_rating','lead_time_days':'lead_time_days','room_price_per_night':'room_price_per_night',**{x:x for x in ['hotel_name','hotel_type','city','room_type','booking_channel','customer_type','meal_plan','payment_method','booking_status']}}
    result['stage_booking_id_match']=set(st.index)==set(b.index)
    result['stage_booking_value_differences']={k:int((b[k]!=st[v]).sum()) for k,v in mappings.items()}
    for k,v in [('booking_date_key','booking_date'),('scheduled_check_in_date_key','check_in_date'),('scheduled_check_out_date_key','check_out_date')]:
        result['stage_booking_value_differences'][k]=int((b[k]!=st[v].str.replace('-','').astype(int)).sum())
    stay_i=stay.set_index('booking_id').sort_index(); expected=b.loc[stay_i.index]
    result['stay_booking_value_differences']={k:int((stay_i[k]!=expected[v]).sum()) for k,v in {'recorded_adults':'booked_adults','recorded_children':'booked_children','recorded_total_guests':'booked_total_guests',**{x:x for x in ['booking_date_key','scheduled_check_in_date_key','scheduled_check_out_date_key','hotel_key','room_type_key','customer_type_key','booking_channel_key','meal_plan_key','booked_rooms','scheduled_nights','scheduled_weekend_nights']}}.items()}
    con.close()
    return result

if __name__=='__main__':
    result=audit()
    print(json.dumps(result,indent=2))
    (ROOT/'docs').mkdir(exist_ok=True)
    (ROOT/'docs/audit_results.json').write_text(json.dumps(result,indent=2))
