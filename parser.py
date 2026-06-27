from pymavlink import mavutil


def parse_bin_log(filepath):
    CAPTURE = {
        "GPS": [], "ATT": [], "BARO": [], "IMU": [],
        "BAT": [], "ERR": [], "MODE": [], "CTUN": [],
        "EV": [], "MSG": [], "RCIN": [], "VIBE": [],
        "POWR": [], "NTUN": [], "PM": [],
    }
    try:
        mlog = mavutil.mavlink_connection(filepath)
        count = 0
        while True:
            msg = mlog.recv_match(blocking=False)
            if msg is None:
                break
            t = msg.get_type()
            if t in CAPTURE:
                CAPTURE[t].append(msg.to_dict())
            count += 1
        print(f"[Parser] Processed {count} total messages")
        for k, v in CAPTURE.items():
            if v:
                print(f"  {k}: {len(v)} records")
    except Exception as e:
        print(f"[Parser] Error: {e}")
    return CAPTURE


def summarize_for_llm(data):
    lines = []
    lines.append("=== ARDUPILOT FLIGHT LOG ANALYSIS DATA ===\n")

    # Flight Events
    if data["EV"]:
        lines.append(f"[EVENTS] Total: {len(data['EV'])}")
        for e in data["EV"]:
            lines.append(f"  TimeUS={e.get('TimeUS','?')} | EventID={e.get('Id','?')}")

    # System Messages
    if data["MSG"]:
        lines.append(f"\n[SYSTEM MESSAGES] Total: {len(data['MSG'])}")
        for m in data["MSG"][:30]:
            lines.append(f"  {m.get('Message','').strip()}")

    # GPS
    if data["GPS"]:
        gps = data["GPS"]
        speeds = [g["Spd"]   for g in gps if "Spd"   in g]
        alts   = [g["Alt"]   for g in gps if "Alt"   in g]
        lats   = [g["Lat"]   for g in gps if "Lat"   in g]
        lngs   = [g["Lng"]   for g in gps if "Lng"   in g]
        sats   = [g["NSats"] for g in gps if "NSats" in g]
        hdops  = [g["HDop"]  for g in gps if "HDop"  in g]
        lines.append(f"\n[GPS] Records: {len(gps)}")
        if speeds: lines.append(f"  Speed     → Max: {max(speeds):.2f} m/s | Avg: {sum(speeds)/len(speeds):.2f} m/s")
        if alts:   lines.append(f"  Altitude  → Max: {max(alts):.2f} m   | Min: {min(alts):.2f} m")
        if lats:   lines.append(f"  Position  → Start: ({lats[0]:.6f}, {lngs[0]:.6f}) | End: ({lats[-1]:.6f}, {lngs[-1]:.6f})")
        if sats:   lines.append(f"  Satellites→ Avg: {sum(sats)/len(sats):.1f} | Min: {min(sats)}")
        if hdops:  lines.append(f"  HDOP      → Avg: {sum(hdops)/len(hdops):.2f} (< 1.5 is good)")

    # Attitude
    if data["ATT"]:
        att     = data["ATT"]
        rolls   = [a["Roll"]  for a in att if "Roll"  in a]
        pitches = [a["Pitch"] for a in att if "Pitch" in a]
        yaws    = [a["Yaw"]   for a in att if "Yaw"   in a]
        lines.append(f"\n[ATTITUDE] Records: {len(att)}")
        if rolls:   lines.append(f"  Roll  → Max: {max(rolls):.1f}° | Min: {min(rolls):.1f}° | Avg: {sum(rolls)/len(rolls):.2f}°")
        if pitches: lines.append(f"  Pitch → Max: {max(pitches):.1f}° | Min: {min(pitches):.1f}° | Avg: {sum(pitches)/len(pitches):.2f}°")
        if yaws:    lines.append(f"  Yaw range: {min(yaws):.1f}° to {max(yaws):.1f}°")

    # Barometer
    if data["BARO"]:
        baro  = data["BARO"]
        balts = [b["Alt"]  for b in baro if "Alt"  in b]
        temps = [b["Temp"] for b in baro if "Temp" in b]
        lines.append(f"\n[BAROMETER] Records: {len(baro)}")
        if balts: lines.append(f"  Alt   → Max: {max(balts):.2f} m | Min: {min(balts):.2f} m")
        if temps: lines.append(f"  Temp  → Avg: {sum(temps)/len(temps):.1f}°C")

    # Battery
    if data["BAT"]:
        bat   = data["BAT"]
        volts = [b["Volt"]    for b in bat if "Volt"    in b]
        currs = [b["Curr"]    for b in bat if "Curr"    in b]
        mahs  = [b["CurrTot"] for b in bat if "CurrTot" in b]
        lines.append(f"\n[BATTERY] Records: {len(bat)}")
        if volts: lines.append(f"  Voltage → Start: {volts[0]:.2f}V | End: {volts[-1]:.2f}V | Min: {min(volts):.2f}V")
        if currs: lines.append(f"  Current → Max: {max(currs):.2f}A | Avg: {sum(currs)/len(currs):.2f}A")
        if mahs:  lines.append(f"  mAh used: {mahs[-1]:.1f} mAh")

    # Vibration
    if data["VIBE"]:
        vibe = data["VIBE"]
        vx = [v["VibeX"] for v in vibe if "VibeX" in v]
        vy = [v["VibeY"] for v in vibe if "VibeY" in v]
        vz = [v["VibeZ"] for v in vibe if "VibeZ" in v]
        lines.append(f"\n[VIBRATION] Records: {len(vibe)}")
        if vx: lines.append(f"  VibeX → Avg: {sum(vx)/len(vx):.2f} | Max: {max(vx):.2f}  (< 30 normal)")
        if vy: lines.append(f"  VibeY → Avg: {sum(vy)/len(vy):.2f} | Max: {max(vy):.2f}")
        if vz: lines.append(f"  VibeZ → Avg: {sum(vz)/len(vz):.2f} | Max: {max(vz):.2f}")

    # IMU
    if data["IMU"]:
        imu  = data["IMU"]
        accx = [i["AccX"] for i in imu if "AccX" in i]
        lines.append(f"\n[IMU] Records: {len(imu)}")
        if accx: lines.append(f"  AccX range: {min(accx):.2f} to {max(accx):.2f} m/s²")

    # RC Input
    if data["RCIN"]:
        rcin = data["RCIN"]
        ch3  = [r["C3"] for r in rcin if "C3" in r]
        lines.append(f"\n[RC INPUT] Records: {len(rcin)}")
        if ch3: lines.append(f"  Throttle(CH3) → Min: {min(ch3)} | Max: {max(ch3)} | Avg: {int(sum(ch3)/len(ch3))}")

    # Errors
    if data["ERR"]:
        lines.append(f"\n[ERRORS] Total: {len(data['ERR'])} WARNING")
        for e in data["ERR"]:
            lines.append(f"  Subsystem={e.get('Subsys','?')} | ErrorCode={e.get('ECode','?')} | TimeUS={e.get('TimeUS','?')}")

    # Flight Mode Changes
    if data["MODE"]:
        lines.append(f"\n[FLIGHT MODES] Changes: {len(data['MODE'])}")
        for m in data["MODE"]:
            lines.append(f"  Mode={m.get('Mode','?')} | ModeNum={m.get('ModeNum','?')} | TimeUS={m.get('TimeUS','?')}")

    lines.append("\n=== END OF LOG DATA ===")
    return "\n".join(lines)