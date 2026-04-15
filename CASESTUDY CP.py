import streamlit as st
import pandas as pd
import math
from PIL import Image
import plotly.graph_objects as go
import io

def calculate_leveling():
    # 1. Konfigurasi Halaman & Tema
    st.set_page_config(
        page_title="Sistem Automasi Ukur Aras", 
        page_icon="🏗️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # 2. Advanced CSS Customization
    st.markdown("""
        <style>
            .stApp {
                background: linear-gradient(135deg, #0e1117 0%, #1a1c24 100%);
            }
            [data-testid="stMetricValue"] {
                font-size: 28px;
                color: #ff4b4b;
            }
            .stMetric {
                background-color: rgba(30, 33, 48, 0.5);
                backdrop-filter: blur(10px);
                padding: 20px;
                border-radius: 15px;
                border: 1px solid rgba(255, 255, 255, 0.1);
                transition: transform 0.3s ease;
            }
            .stMetric:hover {
                transform: translateY(-5px);
                border-color: #ff4b4b;
            }
            .stTabs [data-baseweb="tab-list"] {
                gap: 8px;
                background-color: transparent;
            }
            .stTabs [data-baseweb="tab"] {
                height: 50px;
                background-color: #1e2130;
                border-radius: 10px 10px 0px 0px;
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.1);
                padding: 10px 25px;
            }
            .stTabs [aria-selected="true"] {
                background-color: #ff4b4b !important;
                border: none !important;
                font-weight: bold;
            }
            .stButton > button {
                border-radius: 10px;
                font-weight: 600;
                transition: all 0.3s ease;
            }
            .stDataFrame {
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 15px;
            }
        </style>
    """, unsafe_allow_html=True)

    # --- INITIALIZE SESSION STATE (CIRI ANTI DATA LOSS) ---
    if 'main_df' not in st.session_state:
        num_rows = 10
        df_init = pd.DataFrame({
            'Stesen/Catatan': ['TBM 1'] + [''] * (num_rows-2) + ['TBM 2'],
            'BS': [0.000] * num_rows,
            'IS': [0.000] * num_rows,
            'FS': [0.000] * num_rows,
            'Jarak (m)': [0.00] * num_rows
        })
        st.session_state.main_df = df_init
        st.session_state.history = [df_init.copy()]
        st.session_state.redo_stack = []
        st.session_state.v_key = 0 

    # --- SIDEBAR ---
    with st.sidebar:
        st.markdown("<h2 style='text-align: center; color: #ff4b4b;'>PRO SURVEYOR</h2>", unsafe_allow_html=True)
        try:
            logo = Image.open("Poli_Logo (1).png")
            st.image(logo, use_container_width=True)
        except:
            st.markdown("""
                <div style='background-color: #1e2130; padding: 20px; border-radius: 15px; text-align: center; border: 1px dashed #3e424b;'>
                    <span style='font-size: 40px;'>🏢</span><br>
                    <small style='color: #888;'>Logo Politeknik</small>
                </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        st.subheader("🛠️ Parameter Utama")
        kaedah = st.radio("Pilih Kaedah:", ["Naik & Turun", "TGK (Garis Kolimasi)"], help="Pilih algoritma pengiraan.")
        
        with st.expander("📍 Aras Laras Rujukan (TBM)", expanded=True):
            tbm_awal = st.number_input("Mula (TBM 1)", value=0.000, format="%.3f")
            tbm_akhir = st.number_input("Akhir (TBM 2)", value=0.000, format="%.3f")
        
        st.markdown("---")
        st.subheader("🎮 Navigasi Data")
        col_u, col_r = st.columns(2)
        
        with col_u:
            if st.button("↩️ Undo", use_container_width=True):
                if len(st.session_state.history) > 1:
                    st.session_state.redo_stack.append(st.session_state.main_df.copy())
                    st.session_state.history.pop()
                    st.session_state.main_df = st.session_state.history[-1].copy()
                    st.session_state.v_key += 1
                    st.rerun()
        
        with col_r:
            if st.button("↪️ Redo", use_container_width=True):
                if st.session_state.redo_stack:
                    next_state = st.session_state.redo_stack.pop()
                    st.session_state.history.append(next_state.copy())
                    st.session_state.main_df = next_state.copy()
                    st.session_state.v_key += 1
                    st.rerun()
        
        if st.button("🗑️ Reset Semua", use_container_width=True, type="primary"):
            st.session_state.clear()
            st.rerun()

    # --- MAIN UI ---
    st.markdown(f"""
        <div style='background-color: rgba(255,75,75,0.1); padding: 15px; border-radius: 10px; border-left: 5px solid #ff4b4b; margin-bottom: 25px;'>
            <h1 style='margin:0; color: white; font-size: 24px;'>🏗️ SISTEM AUTOMASI UKUR ARAS</h1>
            <h4 style='margin:0; color: #ff4b4b;'>Mod Aktif: {kaedah}</h4>
            <small style='color: #ccc;'>Sila isi jadual di bawah dengan nilai cerapan lapangan anda.</small>
        </div>
    """, unsafe_allow_html=True)

    def style_input_df(df):
        return df.style.set_properties(**{'background-color': 'rgba(14, 47, 68, 0.3)', 'border': '1px solid #1e2130'}, subset=['BS']) \
                        .set_properties(**{'background-color': 'rgba(46, 59, 35, 0.3)'}, subset=['IS']) \
                        .set_properties(**{'background-color': 'rgba(74, 30, 30, 0.3)'}, subset=['FS'])

    # --- DATA EDITOR WITH FORM (UNTUK ANTI DATA LOSS SEMASA LOADING) ---
    # Membungkus editor di dalam form memastikan data tidak di-reset semasa loading widget lain
    with st.form("main_data_form", border=False):
        edited_df = st.data_editor(
            style_input_df(st.session_state.main_df), 
            num_rows="dynamic", 
            use_container_width=True,
            key=f"editor_v{st.session_state.v_key}",
            column_config={
                "BS": st.column_config.NumberColumn("Backsight (BS)", format="%.3f"),
                "IS": st.column_config.NumberColumn("Intersight (IS)", format="%.3f"),
                "FS": st.column_config.NumberColumn("Foresight (FS)", format="%.3f"),
                "Jarak (m)": st.column_config.NumberColumn("Jarak", format="%.2f m")
            }
        )
        
        # Butang proses di dalam form untuk mengunci data
        submit_btn = st.form_submit_button("🚀 PROSES DATA & JANA PROFIL", use_container_width=True)

    # Update history hanya jika data benar-benar berubah (di luar form logic)
    if not edited_df.equals(st.session_state.main_df):
        st.session_state.history.append(edited_df.copy())
        st.session_state.main_df = edited_df.copy()
        st.session_state.redo_stack = []

    if submit_btn:
        with st.spinner("Sedang memproses... Sila tunggu."):
            data = edited_df.values.tolist()
            results = []
            current_rl = tbm_awal
            total_bs, total_fs = 0.0, 0.0
            total_rise, total_fall = 0.0, 0.0
            total_dist = 0.0 
            
            # Logik Pengiraan (Asal)
            for i in range(len(data)):
                stesen = str(data[i][0]) if data[i][0] else f"Stesen {i}"
                bs = float(data[i][1]) if data[i][1] else 0.0
                is_val = float(data[i][2]) if data[i][2] else 0.0
                fs = float(data[i][3]) if data[i][3] else 0.0
                dist = float(data[i][4]) if data[i][4] else 0.0
                
                rise, fall = 0.0, 0.0
                
                if i == 0:
                    current_rl = tbm_awal
                    tgk = current_rl + bs if bs != 0 else 0
                else:
                    reading_semasa = is_val if is_val != 0 else fs
                    prev_bs = float(data[i-1][1])
                    prev_is = float(data[i-1][2])
                    reading_sebelum = prev_bs if prev_bs != 0 else prev_is
                    
                    if reading_sebelum != 0 and reading_semasa != 0:
                        diff = reading_sebelum - reading_semasa
                        if diff > 0:
                            rise = diff
                            total_rise += rise
                        else:
                            fall = abs(diff)
                            total_fall += fall
                    
                    if kaedah == "TGK (Garis Kolimasi)":
                        current_rl = tgk - reading_semasa
                        if bs != 0:
                            tgk = current_rl + bs
                    else:
                        current_rl = current_rl + rise - fall

                if kaedah == "TGK (Garis Kolimasi)":
                    display_tgk = tgk if (bs != 0 or i == 0) else 0.0
                    results.append([stesen, bs, is_val, fs, display_tgk, current_rl, dist])
                else:
                    results.append([stesen, bs, is_val, fs, rise, fall, current_rl, dist])
                
                total_bs += bs
                total_fs += fs
                total_dist = dist

            cols = ['Stesen', 'BS', 'IS', 'FS', 'TGK', 'Aras Laras', 'Jarak'] if kaedah == "TGK (Garis Kolimasi)" else ['Stesen', 'BS', 'IS', 'FS', 'Naik', 'Turun', 'Aras Laras', 'Jarak']
            df_res = pd.DataFrame(results, columns=cols)
            
            dist_km = total_dist / 1000
            had_tikaian = 0.012 * math.sqrt(dist_km) if dist_km > 0 else 0.000
            miskala = df_res['Aras Laras'].iloc[-1] - tbm_akhir
            status_tikaian = "DITERIMA" if abs(miskala) <= abs(had_tikaian) else "DITOLAK"
            
            num_points = len(df_res) - 1
            df_res['Pembetulan'] = 0.0
            df_res['RL Sebenar'] = 0.0
            for j in range(len(df_res)):
                if j == 0:
                    df_res.at[j, 'RL Sebenar'] = tbm_awal
                else:
                    corr = -(miskala / num_points) * j if num_points > 0 else 0
                    df_res.at[j, 'Pembetulan'] = corr
                    df_res.at[j, 'RL Sebenar'] = df_res.at[j, 'Aras Laras'] + corr

            status_color = "#00c853" if status_tikaian == "DITERIMA" else "#ff1744"
            
            st.markdown("---")
            st.subheader("📊 Rumusan Eksekutif")
            
            csv = df_res.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Muat Turun Hasil Pengiraan (CSV)",
                data=csv,
                file_name='hasil_ukur_aras.csv',
                mime='text/csv',
                use_container_width=True
            )

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Miskala Akhir", f"{miskala:.3f} m")
            c2.metric("Had Tikaian Kerja", f"±{had_tikaian:.3f} m")
            c3.metric("Total Jarak Laluan", f"{total_dist:.2f} m")
            with c4:
                st.markdown(f"""
                    <div style='background-color: rgba(30, 33, 48, 0.5); padding: 20px; border-radius: 15px; border: 1px solid rgba(255, 255, 255, 0.1); text-align: center;'>
                        <small style='color: #888;'>STATUS TIKAIAN</small><br>
                        <span style='font-size: 28px; color: {status_color}; font-weight: bold;'>{status_tikaian}</span>
                    </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            tab_data, tab_plot, tab_diagram = st.tabs(["📄 Fieldbook Muktamad", "📈 Graf Profil Garisan", "🖼️ Gambar Rajah Skematik"])
            
            with tab_data:
                st.dataframe(df_res.style.format(precision=3), use_container_width=True)

            y_min = df_res['RL Sebenar'].min()
            y_max = df_res['RL Sebenar'].max()
            
            with tab_plot:
                fig_line = go.Figure()
                fig_line.add_trace(go.Scatter(
                    x=df_res['Jarak'], y=df_res['RL Sebenar'],
                    mode='markers+lines', name='Aras Laras Sebenar',
                    line=dict(color='#ff4b4b', width=4),
                    marker=dict(size=10, symbol='diamond', line=dict(color='white', width=2)),
                    fill='tozeroy', fillcolor='rgba(255, 75, 75, 0.1)'
                ))
                fig_line.update_layout(
                    xaxis_title="Jarak (m)", 
                    yaxis_title="Ketinggian (m)", 
                    template="plotly_dark", 
                    hovermode="x unified",
                    yaxis=dict(range=[y_min - 2, y_max + 2])
                )
                st.plotly_chart(fig_line, use_container_width=True)

            with tab_diagram:
                fig_diagram = go.Figure()
                fig_diagram.add_trace(go.Scatter(
                    x=df_res['Jarak'], y=df_res['RL Sebenar'],
                    fill='tozeroy', mode='lines', line=dict(color='saddlebrown', width=3),
                    fillcolor='rgba(139, 69, 19, 0.3)', name='Permukaan Tanah'
                ))
                
                active_tgk = 0.0
                for i, row in df_res.iterrows():
                    staff_height = 4.0
                    fig_diagram.add_trace(go.Scatter(
                        x=[row['Jarak'], row['Jarak']], 
                        y=[row['RL Sebenar'], row['RL Sebenar'] + staff_height],
                        mode='lines', line=dict(color='#ffeb3b', width=4),
                        name='Staf Aras', legendgroup="staf", showlegend=True if i==0 else False
                    ))
                    
                    fig_diagram.add_annotation(
                        x=row['Jarak'], y=row['RL Sebenar'], text=f"<b>{row['Stesen']}</b>",
                        showarrow=True, arrowhead=2, ay=40, bgcolor="rgba(0,0,0,0.8)", font=dict(color="white")
                    )

                    if row['BS'] != 0:
                        active_tgk = row['RL Sebenar'] + row['BS']
                        if i + 1 < len(df_res):
                            next_row = df_res.iloc[i+1]
                            mid_x = (row['Jarak'] + next_row['Jarak']) / 2
                            fig_diagram.add_trace(go.Scatter(
                                x=[mid_x], y=[active_tgk - 0.2],
                                mode='markers+text',
                                marker=dict(symbol='triangle-up', size=18, color='#1e88e5', line=dict(color='white', width=2)),
                                name='Alat Aras', legendgroup="alat", showlegend=True if i==0 else False
                            ))
                    
                    if active_tgk != 0 and i > 0:
                        prev_row = df_res.iloc[i-1]
                        fig_diagram.add_trace(go.Scatter(
                            x=[prev_row['Jarak'], row['Jarak']], y=[active_tgk, active_tgk],
                            mode='lines', line=dict(color='white', width=1, dash='dash'),
                            name='Garisan Pandangan', legendgroup="view", showlegend=True if i==1 else False
                        ))

                fig_diagram.update_layout(
                    template="plotly_dark", height=700,
                    title="Profil Skematik Fizikal (Alat Aras & Garisan Pandangan)",
                    xaxis=dict(title="Jarak Kumulatif (m)"),
                    yaxis=dict(title="Aras Laras (m)", range=[y_min - 3, y_max + 7]),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig_diagram, use_container_width=True)

if __name__ == "__main__":
    calculate_leveling()