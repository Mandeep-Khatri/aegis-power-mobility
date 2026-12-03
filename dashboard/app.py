import math
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from telemetry import get_live_telemetry, API_BASE_URL
from vehicle_animation import render_vehicle

st.set_page_config(page_title='AEGIS | Power & Mobility', page_icon='A', layout='wide')
st.markdown('''<style>
.block-container{max-width:1440px;padding-top:2rem;padding-bottom:2rem}
[data-testid="stMetric"]{background:#181818;border:1px solid #303030;border-radius:4px;padding:16px;min-height:100px}
[data-testid="stMetricLabel"]{color:#b3b3b3}
[data-testid="stMetricValue"]{font-size:1.8rem}
[data-testid="stSidebar"]{border-right:1px solid #303030}
h1,h2,h3{letter-spacing:-.025em}
[data-testid="stAlert"]{border-radius:4px}
[data-testid="stSidebar"]{background:#101010}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:4px}
.brand{font-size:2.2rem;font-weight:850;letter-spacing:.07em;color:#e50914;margin:0 0 .25rem}
[data-testid="stHeader"]{background:#141414}
[data-testid="stSidebar"] [role="radiogroup"]{gap:.5rem}
[data-testid="stSidebar"] label{padding:.35rem .15rem}
[data-testid="stMetricValue"]{font-weight:600}
[data-testid="stCaptionContainer"]{color:#b3b3b3}
[data-testid="stPlotlyChart"]{border:1px solid #303030;border-radius:4px;padding:10px}


</style>''', unsafe_allow_html=True)

st.sidebar.markdown('<div class="brand">AEGIS</div>', unsafe_allow_html=True)
st.sidebar.caption('TEAM 04 / POWER & MOBILITY')
page = st.sidebar.radio('Workspace',['Overview', 'Live Simulation','Power','Mobility','Diagnostics','Analytics'], label_visibility='collapsed')
refresh = st.sidebar.toggle('Live updates', value=True)
st.sidebar.caption('Integrated simulation • Read-only')
st.sidebar.caption('Alabama A&M University · Senior Problem Project')
st.title(page)
st.caption('Integrated simulation / Power & Mobility')

def metric_row(items):
    for col, (name, value) in zip(st.columns(len(items)), items):
        col.metric(name, value)

def chart(df, column, color, title):
    fig = go.Figure(go.Scatter(x=df['Time'], y=df[column], mode='lines', line=dict(color=color,width=2), name=column))
    fig.update_layout(template='plotly_dark',height=260, paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)', margin=dict(l=12,r=12,t=12,b=12),xaxis_title='Simulation time (s)',yaxis_title=column,showlegend=False, font=dict(color='#b3b3b3'), xaxis=dict(gridcolor='#303030'), yaxis=dict(gridcolor='#303030'))
    st.markdown('**'+title+'**')
    st.plotly_chart(fig,use_container_width=True, key='history_'+column)

@st.fragment(run_every=3 if refresh else None)
def monitor():
    data = get_live_telemetry()
    if data is None:
        st.error(
            "Telemetry unavailable. Check the AEGIS simulation connection."
        )
        return
    try:
        speed = float(data['actual_speed_mps'])
        battery = float(data['batt_pct'])
        power = float(data['bus_power_kw'])*1000
        tick = float(data['simulation_time'])
        if not all(math.isfinite(v) for v in (speed,battery,power,tick)):
            raise ValueError('Invalid telemetry')
    except (KeyError,TypeError,ValueError):
        st.error('Unexpected telemetry format. The extended API is required.')
        return
    hist = st.session_state.setdefault('telemetry_history_v2', [])
    if hist and tick < hist[-1]['Time']:
        hist.clear()
    if not hist or tick > hist[-1]['Time']:
        hist.append({'Time':tick,'Battery (%)':battery,'Speed (m/s)':speed,'Range (km)':data['estimated_range_km'],'Power (W)':power,'Temperature (°C)':data['cell_max_temp_c']})
        del hist[:-300]
    mode = str(data['system_mode'])
    st.caption(f'Connected to integrated API  |  Simulation time: {tick:.1f} s  |  Mission state: {data["mission_state"]}  |  Mode: {mode}')
    if data['active_faults']:
        st.warning('Active faults reported — see Diagnostics.')
    if data['estop_active']:
        st.error('Emergency stop reported active by simulation.')
    if page == 'Overview':
        metric_row([('State of charge',f'{battery:.2f}%'),('Vehicle speed',f'{speed:.2f} m/s'),('Power draw',f'{power:.0f} W'),('Battery temperature',f'{data["cell_max_temp_c"]:.1f} °C')])
        left,right = st.columns([3,2])
        with left:
            with st.container(border=True):
                st.subheader('Energy availability')
                st.progress(max(0.,min(battery/100,1.)),text=f'{battery:.2f}% state of charge')
                metric_row([('Remaining energy',f'{data["batt_kwh_remaining"]:.3f} kWh'),('Model-estimated range',f'{data["estimated_range_km"]:.2f} km')])
                st.caption('Range is a simulation estimate; it varies with operating state.')
        with right:
            with st.container(border=True):
                st.subheader('Subsystem status')
                st.write('Drivetrain:',data['drivetrain_health'])
                st.write('HV contactor:', 'Closed' if data['hv_contactor_closed'] else 'Open')
                st.write('Auxiliary rails:', f'{sum(bool(r["enabled"]) for r in data["rails"].values())} / {len(data["rails"])} enabled')
                st.write('Brakes:', 'Engaged' if data['brakes'] else 'Not all engaged')
        chart(pd.DataFrame(hist),'Battery (%)','#f0f0f0','Recent battery history')

    elif page == "Live Simulation":

        st.header("Live Simulation")

        st.caption(
            "AEGIS integrated five-team software simulation"
        )

        if API_BASE_URL == "http://127.0.0.1:8090":
            components.iframe(
                API_BASE_URL,
                height=1100,
                scrolling=True
            )
        else:
            st.info(
                "The operator console is available in the local simulation. "
                "Cloud mode supports read-only telemetry monitoring."
            )
    elif page == 'Power':
        metric_row([('Bus voltage',f'{data["bus_voltage_v"]:.2f} V'),('Bus current',f'{data["bus_current_a"]:.2f} A'),('Remaining energy',f'{data["batt_kwh_remaining"]:.3f} kWh'),('Power draw',f'{power:.0f} W')])
        st.subheader('Auxiliary distribution')
        rails = list(data['rails'].values())
        for col,r in zip(st.columns(max(1,len(rails))),rails):
            with col,st.container(border=True):
                st.markdown('**'+r['name']+'**')
                st.metric('Voltage',f'{r["measured_v"]:.2f} V')
                ratio=r['current_a']/r['max_current_a'] if r['max_current_a']>0 else 0
                st.progress(max(0.,min(ratio,1.)),text=f'{ratio*100:.1f}% utilization')
                st.caption(f'{r["current_a"]:.1f} / {r["max_current_a"]:.1f} A · Ripple {r["ripple_mv_pp"]} mV')
                st.write('Fuse tripped' if r['efuse_tripped'] else ('Enabled' if r['enabled'] else 'Disabled'))
        chart(pd.DataFrame(hist),'Power (W)','#f0f0f0','Power draw history')
    elif page == 'Mobility':
        metric_row([('Speed limit',f'{data["speed_limit_mps"]:.2f} m/s'),('Drivetrain',data['drivetrain_health'])])
        render_vehicle(speed)
        st.caption('Illustrative motion based on measured simulation speed, not a position map.')
        st.subheader('Motor and drivetrain')
        motors=list(data['motors'].values())
        for col,m in zip(st.columns(max(1,len(motors))),motors):
            with col,st.container(border=True):
                st.markdown('**'+m['side'].title()+' motor**')
                metric_row([('RPM',f'{m["rpm"]:.1f}'),('Torque',f'{m["torque_nm"]:.2f} Nm')])
                st.write(f'Current: {m["current_a"]:.2f} A · Controller: {m["controller_temp_c"]:.1f} °C')
                st.write('Brake:', 'Engaged' if m['brake_engaged'] else 'Released')
                st.write('Reported fault:',m['fault'])
    elif page == 'Diagnostics':
        metric_row([('Emergency stop','Active' if data['estop_active'] else 'Clear'),('Precharge','Complete' if data['precharge_complete'] else 'Incomplete'),('HV contactor','Closed' if data['hv_contactor_closed'] else 'Open')])
        st.write('BMS balancing:', 'Active' if data['bms_balancing_active'] else 'Inactive')
        st.write('Active faults:',data['active_faults'] or 'None reported')
        st.write('Refusal:',data.get('refusal') or 'None reported')
        with st.expander('Recorded integration evidence'):
            metric_row([('Original integration suites','24/24'),('Console regression','3/3')])
            st.caption('Separate recorded runs: 24 before the API extension; 3 afterward. Not a current test execution or formal sign-off.')
    else:
        df=pd.DataFrame(hist)
        st.caption(f'{len(df)} samples retained in this browser session (maximum 300).')
        a,b=st.columns(2)
        with a: chart(df,'Battery (%)','#f0f0f0','Battery state of charge')
        with b: chart(df,'Speed (m/s)','#f0f0f0','Vehicle speed')
        a,b=st.columns(2)
        with a: chart(df,'Power (W)','#e50914','Power draw')
        with b: chart(df,'Temperature (°C)','#b3b3b3','Battery temperature')
        chart(df,'Range (km)','#b3b3b3','Model-estimated range')
        st.download_button('Export telemetry CSV',df.to_csv(index=False),'aegis_team4_telemetry.csv','text/csv')
    st.caption('Software simulation only · Local monitoring · No control commands')

monitor()
