import sqlite3
import pandas as pd
import plotly.express as px

# ── 1. LOAD CSV INTO SQLITE ──────────────────────────────
conn = sqlite3.connect('hotel_bookings.db')

df_raw = pd.read_csv('hotel_bookings.csv')
df_raw.to_sql('bookings', conn, if_exists='replace', index=False)
print("Loaded!", df_raw.shape)


# ── 2. RUN QUERIES AND LOAD RESULTS ─────────────────────
# Monthly Revenue
monthly_revenue = pd.read_sql_query("""
    SELECT arrival_date_year,
           arrival_date_month,
           ROUND(SUM(adr * (stays_in_weekend_nights + stays_in_week_nights)), 2) AS total_revenue
    FROM bookings
    WHERE is_canceled = 0
    GROUP BY arrival_date_year, arrival_date_month
    ORDER BY arrival_date_year, arrival_date_month
""", conn)

# Cancellation by Country
cancellation_by_country = pd.read_sql_query("""
    SELECT country,
           COUNT(*) AS total_bookings,
           SUM(is_canceled) AS cancellations,
           ROUND(SUM(is_canceled) * 100.0 / COUNT(*), 2) AS cancellation_rate
    FROM bookings
    GROUP BY country
    HAVING COUNT(*) >= 100                                        
    ORDER BY cancellation_rate DESC
    LIMIT 15
""", conn)

# Revenue by Room Type
room_revenue = pd.read_sql_query("""
    SELECT reserved_room_type,
           COUNT(*) AS bookings,
           ROUND(AVG(adr), 2) AS avg_daily_rate,
           ROUND(SUM(adr * (stays_in_weekend_nights + stays_in_week_nights)), 2) AS total_revenue
    FROM bookings
    WHERE is_canceled = 0
    GROUP BY reserved_room_type
    ORDER BY total_revenue DESC
""", conn)

# Peak Seasons
peak_seasons = pd.read_sql_query("""
    SELECT arrival_date_month,
           COUNT(*) AS total_arrivals,
           ROUND(AVG(lead_time), 0) AS avg_days_booked_in_advance
    FROM bookings
    WHERE is_canceled = 0
    GROUP BY arrival_date_month
""", conn)




# ── 3. CHARTS ────────────────────────────────────────────
# Fix month order
month_order = ['January','February','March','April','May','June',
               'July','August','September','October','November','December']

# Chart 1 — Monthly Revenue Line Chart
monthly_revenue['label'] = (monthly_revenue['arrival_date_year'].astype(str) 
                            + ' ' + monthly_revenue['arrival_date_month'])

fig1 = px.line(monthly_revenue, 
               x='label', 
               y='total_revenue',
               title='Monthly Revenue Trend',
               labels={'label': 'Month', 'total_revenue': 'Total Revenue (USD)'},
               markers=True)
fig1.update_layout(xaxis_tickangle=-45)
fig1.write_html('chart_monthly_revenue.html')


# Chart 2 — Cancellation Rate by Country
fig2 = px.bar(cancellation_by_country,
              x='country',
              y='cancellation_rate',
              title='Top 15 Countries by Cancellation Rate',
              labels={'country': 'Country', 'cancellation_rate': 'Cancellation Rate (%)'},
              color='cancellation_rate',
              color_continuous_scale='Reds')
fig2.write_html('chart_cancellation_by_country.html')


# Chart 3 — Revenue by Room Type
fig3 = px.bar(room_revenue,
              x='reserved_room_type',
              y='total_revenue',
              title='Total Revenue by Room Type',
              labels={'reserved_room_type': 'Room Type', 'total_revenue': 'Total Revenue (USD)'},
              color='avg_daily_rate',
              color_continuous_scale='Blues',
              text='bookings')
fig3.update_traces(textposition='outside')
fig3.write_html('chart_room_revenue.html')


# Chart 4 — Peak Seasons
peak_seasons['arrival_date_month'] = pd.Categorical(
    peak_seasons['arrival_date_month'], categories=month_order, ordered=True)
peak_seasons = peak_seasons.sort_values('arrival_date_month')

fig4 = px.bar(peak_seasons,
              x='arrival_date_month',
              y='total_arrivals',
              title='Arrivals by Month (Peak Season Analysis)',
              labels={'arrival_date_month': 'Month', 'total_arrivals': 'Total Arrivals'},
              color='avg_days_booked_in_advance',
              color_continuous_scale='Greens')
fig4.write_html('chart_peak_seasons.html')

print("All charts saved!")
conn.close()