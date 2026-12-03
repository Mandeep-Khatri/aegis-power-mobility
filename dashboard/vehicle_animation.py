import math
import streamlit.components.v1 as components


def render_vehicle(speed):
    speed = abs(float(speed))
    if not math.isfinite(speed):
        return
    duration = 1.5 / max(speed, 0.01)
    state = "running" if speed > 0 else "paused"
    status = "MOVING" if speed > 0 else "STATIONARY"
    html = f"""
    <style>
    * {{box-sizing:border-box}}
    body {{margin:0;font:14px Arial,sans-serif;color:#f5f5f5}}
    .panel {{border:1px solid #303030;border-radius:4px;padding:16px;background:#181818}}
    .road {{position:relative;height:170px;background:#262626;border-top:2px solid #555;border-bottom:2px solid #555;overflow:hidden}}
    .lane {{position:absolute;top:50%;width:200%;height:2px;background:repeating-linear-gradient(90deg,#777 0px,#777 36px,transparent 36px,transparent 100px);animation:move {duration}s linear infinite;animation-play-state:{state}}}
    .vehicle {{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:132px;height:66px;background:#d4d4d4;border:2px solid #999;border-radius:9px;display:flex;align-items:center;justify-content:center;color:#141414;font-weight:600;letter-spacing:2px}}
    .wheel {{position:absolute;width:24px;height:12px;border-radius:3px;background:#111}}
    .a {{top:-9px;left:12px}} .b {{top:-9px;right:12px}} .c {{bottom:-9px;left:12px}} .d {{bottom:-9px;right:12px}}
    .metrics {{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:16px}}
    .metric {{border-top:1px solid #303030;padding:12px 4px 2px}}
    .label {{font-size:11px;color:#b3b3b3;text-transform:uppercase;letter-spacing:.7px}}
    .value {{font-size:clamp(13px,2.5vw,21px);font-weight:600;margin-top:6px;font-variant-numeric:tabular-nums}}
    @keyframes move {{from {{transform:translateX(0)}} to {{transform:translateX(-100px)}}}}
    </style>
    <div class="panel"><div class="road"><div class="lane"></div><div class="vehicle"><i class="wheel a"></i><i class="wheel b"></i><i class="wheel c"></i><i class="wheel d"></i>AEGIS</div></div>
    <div class="metrics"><div class="metric"><div class="label">Speed</div><div class="value">{speed:.2f} m/s</div></div><div class="metric"><div class="label">Speed (km/h)</div><div class="value">{speed*3.6:.2f}</div></div><div class="metric"><div class="label">Motion</div><div class="value">{status}</div></div></div></div>
    """
    components.html(html, height=290)
