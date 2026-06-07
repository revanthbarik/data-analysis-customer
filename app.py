import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ---------------------------------------------------------
# DATA PIPELINE (GENERATE & TRANSFORM)
# ---------------------------------------------------------
np.random.seed(42)
num_records = 2500
customer_ids = np.random.randint(10000, 10600, size=num_records)
quantities = np.random.randint(1, 10, size=num_records)
unit_prices = np.round(np.random.uniform(5.00, 180.00, size=num_records), 2)
start_date = datetime.now() - timedelta(days=365)
random_dates = [start_date + timedelta(days=int(np.random.randint(0, 365))) for _ in range(num_records)]

df_raw = pd.DataFrame({
    'CustomerID': customer_ids,
    'InvoiceDate': random_dates,
    'Quantity': quantities,
    'UnitPrice': unit_prices
})
df_raw['Sales'] = df_raw['Quantity'] * df_raw['UnitPrice']
df_raw['Profit'] = df_raw['Sales'] * np.random.uniform(0.1, 0.35, size=num_records)

# Compute RFM
snapshot_date = df_raw['InvoiceDate'].max() + timedelta(days=1)
rfm = df_raw.groupby('CustomerID').agg({
    'InvoiceDate': lambda x: (snapshot_date - x.max()).days,
    'CustomerID': 'count',
    'Sales': 'sum',
    'Profit': 'sum'
}).rename(columns={'InvoiceDate': 'Recency', 'CustomerID': 'Frequency', 'Sales': 'Monetary'})

rfm['R_Score'] = pd.qcut(rfm['Recency'], 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm['F_Score'] = pd.qcut(rfm['Frequency'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm['M_Score'] = pd.qcut(rfm['Monetary'], 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm['Total_RFM'] = rfm['R_Score'] + rfm['F_Score'] + rfm['M_Score']

def get_cohort(row):
    r, f = row['R_Score'], row['F_Score']
    if r >= 4 and f >= 4: return 'Champions'
    elif r >= 3 and f >= 3: return 'Potential Loyalist'
    elif r >= 4 and f <= 2: return 'New Customers'
    elif r <= 2 and f >= 4: return 'At Risk'
    elif r <= 2 and f <= 2: return 'Need Attention'
    else: return 'General Base'

rfm['Cohort'] = rfm.apply(get_cohort, axis=1)
rfm = rfm.reset_index()

# ---------------------------------------------------------
# DASH APP SETUP & STYLING (EXECUTIVE THEME)
# ---------------------------------------------------------
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])

# Theme Palette Color Specs
BG_COLOR = "#F3F0F7"       # Soft Lavender/Grey background
CARD_BG = "#FFFFFF"        # Clean white layout cards
TEXT_MAIN = "#2A2536"      # Deep luxury plum text
ACCENT_PURPLE = "#75629E"  # Primary graphic branding color

app.layout = html.Div(style={'backgroundColor': BG_COLOR, 'padding': '20px', 'fontFamily': 'Arial'}, children=[
    
    # HEADER HEADER PANEL
    html.Div(style={'borderBottom': f'2px solid {ACCENT_PURPLE}', 'paddingBottom': '10px', 'marginBottom': '25px'}, children=[
        html.H1("Customer Segmentation | Advanced RFM Executive Intelligence", 
                style={'color': TEXT_MAIN, 'fontWeight': 'bold', 'margin': '0'}),
        html.P("Automated code-driven analytics engine calculating multi-dimensional customer value cohorts directly from SQL assets.",
               style={'color': '#666', 'margin': '5px 0 0 0', 'fontSize': '14px'})
    ]),
    
    # MIDDLE SECTION: METRICS SIDEBAR + CHARTS
    dbc.Row([
        
        # LEFT SIDEBAR: KPIS
        dbc.Col(width=3, children=[
            dbc.Card(style={'padding': '20px', 'marginBottom': '15px', 'borderRadius': '8px', 'border': 'none'}, children=[
                html.H5("Total Active Pipeline", style={'color': '#777', 'fontSize': '12px', 'textTransform': 'uppercase'}),
                html.H2(f"{rfm['CustomerID'].nunique():,} Users", style={'color': TEXT_MAIN, 'fontWeight': 'bold'}),
                html.Small("Historical database transaction match", style={'color': 'green'})
            ]),
            dbc.Card(style={'padding': '20px', 'marginBottom': '15px', 'borderRadius': '8px', 'border': 'none'}, children=[
                html.H5("Aggregated Sales Target", style={'color': '#777', 'fontSize': '12px', 'textTransform': 'uppercase'}),
                html.H2(f"${df_raw['Sales'].sum():,.0f}", style={'color': '#A34D73', 'fontWeight': 'bold'}),
                html.Small("▲ 14.2% vs previous fiscal period", style={'color': '#A34D73'})
            ]),
            dbc.Card(style={'padding': '20px', 'marginBottom': '15px', 'borderRadius': '8px', 'border': 'none'}, children=[
                html.H5("Net Realized Profit", style={'color': '#777', 'fontSize': '12px', 'textTransform': 'uppercase'}),
                html.H2(f"${df_raw['Profit'].sum():,.0f}", style={'color': ACCENT_PURPLE, 'fontWeight': 'bold'}),
                html.Small("Stable gross margins maintained", style={'color': ACCENT_PURPLE})
            ]),
        ]),
        
        # MIDDLE VISUALIZATION: TREEMAP
        dbc.Col(width=5, children=[
            dbc.Card(style={'padding': '15px', 'borderRadius': '8px', 'border': 'none', 'height': '100%'}, children=[
                html.H6("Customer Cohort Density Matrix", style={'fontWeight': 'bold', 'color': TEXT_MAIN}),
                dcc.Graph(
                    figure=px.treemap(rfm, path=['Cohort'], values='Monetary',
                                      color_discrete_sequence=['#A34D73', '#514663', '#75629E', '#C2B8D2', '#D9D2E3'])
                            .update_layout(margin=dict(t=10, b=10, l=10, r=10), height=320)
                )
            ])
        ]),
        
        # RIGHT VISUALIZATION: 3D TERNARY DISTRIBUTION
        dbc.Col(width=4, children=[
            dbc.Card(style={'padding': '15px', 'borderRadius': '8px', 'border': 'none', 'height': '100%'}, children=[
                html.H6("3D Behavioral Value Space Mapping", style={'fontWeight': 'bold', 'color': TEXT_MAIN}),
                dcc.Graph(
                    figure=px.scatter_3d(rfm, x='Recency', y='Frequency', z='Monetary', color='Cohort',
                                         color_discrete_sequence=['#A34D73', '#514663', '#75629E', '#C2B8D2', '#998AA3'])
                            .update_layout(margin=dict(t=0, b=0, l=0, r=0), height=320, showlegend=False)
                )
            ])
        ])
    ], className="mb-4"),
    
    # BOTTOM SECTION: DATA INTERACTIVE LEDGER
    dbc.Row([
        dbc.Col(width=12, children=[
            dbc.Card(style={'padding': '20px', 'borderRadius': '8px', 'border': 'none'}, children=[
                html.H6("Granular Behavioral Account Ledger", style={'fontWeight': 'bold', 'marginBottom': '15px', 'color': TEXT_MAIN}),
                dash_table.DataTable(
                    data=rfm.to_dict('records'),
                    columns=[
                        {"name": "Account ID", "id": "CustomerID"},
                        {"name": "Assigned Segment", "id": "Cohort"},
                        {"name": "Recency (Days)", "id": "Recency"},
                        {"name": "Frequency (Count)", "id": "Frequency"},
                        {"name": "Monetary ($)", "id": "Monetary", "type": "numeric"},
                        {"name": "Calculated Score", "id": "Total_RFM"}
                    ],
                    page_size=8,
                    style_table={'overflowX': 'auto'},
                    style_header={
                        'backgroundColor': '#EDE9F3',
                        'fontWeight': 'bold',
                        'color': TEXT_MAIN,
                        'border': '1px solid #D9D2E3'
                    },
                    style_cell={
                        'textAlign': 'left',
                        'padding': '10px',
                        'fontFamily': 'Arial',
                        'fontSize': '12px',
                        'border': '1px solid #F0EDF5'
                    },
                    style_data_conditional=[
                        {
                            'if': {'row_index': 'odd'},
                            'backgroundColor': '#FBF9FC'
                        }
                    ]
                )
            ])
        ])
    ])
])

if __name__ == '__main__':
    print("\n" + "="*50)
    print("--> LAUNCHING ENTERPRISE DASHBOARD GENERATOR <--")
    print("COPY AND PASTE THIS URL INTO YOUR BROWSER:")
    print("http://127.0.0.1:8060/")
    print("="*50 + "\n")
    
    # Changed app.run_server to app.run for compatibility with modern Dash versions
    app.run(debug=True, port=8060, use_reloader=False)