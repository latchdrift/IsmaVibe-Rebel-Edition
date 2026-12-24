/* IsmaVibe - the DJ travels: colors and scenery for the country that's playing.
   Every country gets its flag colors (the DJ's scarf and the bunting over the stage)
   and one of ten landscapes of our own design, picked by region.
   Pure drawing, no network: the scenes use the same tiny canvas as DJ mode. */
(() => {
  "use strict";

  // main flag colors, most visible first (2-4 each)
  const FLAGS = {
    AD:"0018A8 FEDF00 D0103A", AE:"00732F FFFFFF 000000 FF0000", AF:"000000 D32011 007A36", AG:"CE1126 000000 0072C6 FCD116",
    AI:"012169 FFFFFF C8102E", AL:"E41E20 000000", AM:"D90012 0033A0 F2A800", AO:"CC092F 000000 FFCB00",
    AR:"74ACDF FFFFFF F6B40E", AS:"002B7F FFFFFF BF0A30", AT:"ED2939 FFFFFF", AU:"012169 FFFFFF E4002B",
    AW:"418FDE FBE122 EF3340", AZ:"0092BC E4002B 00AF66", BA:"002395 FECB00 FFFFFF", BB:"00267F FFC726 000000",
    BD:"006A4E F42A41", BE:"000000 FDDA24 EF3340", BF:"EF2B2D 009E49 FCD116", BG:"FFFFFF 00966E D62612",
    BH:"CE1126 FFFFFF", BI:"CE1126 1EB53A FFFFFF", BJ:"008751 FCD116 E8112D", BM:"C8102E 012169 FFFFFF",
    BN:"F7E017 FFFFFF 000000 CF1126", BO:"D52B1E F9E300 007934", BR:"009C3B FFDF00 002776", BS:"00778B FFC72C 000000",
    BT:"FFD520 FF4E12 FFFFFF", BW:"75AADB FFFFFF 000000", BY:"C8313E 4AA657 FFFFFF", BZ:"003F87 CE1126 FFFFFF",
    CA:"FF0000 FFFFFF", CD:"007FFF F7D618 CE1021", CF:"003082 FFFFFF 289728 FFCE00 D21034", CG:"009543 FBDE4A DC241F",
    CH:"FF0000 FFFFFF", CI:"F77F00 FFFFFF 009E60", CK:"012169 FFFFFF", CL:"0039A6 FFFFFF D52B1E",
    CM:"007A5E CE1126 FCD116", CN:"EE1C25 FFFF00", CO:"FCD116 003893 CE1126", CR:"002B7F FFFFFF CE1126",
    CU:"002A8F FFFFFF CF142B", CV:"003893 FFFFFF CF2027 F7D116", CW:"002B7F F9E814 FFFFFF", CY:"FFFFFF D57800 4E5B31",
    CZ:"FFFFFF D7141A 11457E", DE:"000000 DD0000 FFCE00", DJ:"6AB2E7 12AD2B FFFFFF D7141A", DK:"C8102E FFFFFF",
    DM:"006B3F FCD116 000000 D41C30", DO:"002D62 FFFFFF CE1126", DZ:"006233 FFFFFF D21034", EC:"FFDD00 034EA2 ED1C24",
    EE:"0072CE 000000 FFFFFF", EG:"CE1126 FFFFFF 000000 C09300", ER:"4189DD 12AD2B EA0437 FFC726", ES:"AA151B F1BF00",
    ET:"078930 FCDD09 DA121A 0F47AF", FI:"FFFFFF 002F6C", FJ:"68BFE5 FFFFFF CE1126", FM:"75B2DD FFFFFF",
    FO:"FFFFFF 0065BD EF303E", FR:"002395 FFFFFF ED2939", GA:"009E60 FCD116 3A75C4", GB:"012169 FFFFFF C8102E",
    GD:"CE1126 007A5E FCD116", GE:"FFFFFF FF0000", GF:"009543 FDEB01 DC241F", GH:"CE1126 FCD116 006B3F 000000",
    GI:"FFFFFF DA000C F8DD00", GL:"FFFFFF D00C33", GM:"CE1126 0C1C8C 3A7728 FFFFFF", GN:"CE1126 FCD116 009460",
    GP:"002395 FFFFFF ED2939", GQ:"3E9A00 FFFFFF E32118 0073CE", GR:"0D5EAF FFFFFF", GT:"4997D0 FFFFFF",
    GU:"00297B C62139 FFFFFF", GW:"CE1126 FCD116 009E49 000000", GY:"009E49 FCD116 CE1126 000000", HK:"DE2910 FFFFFF",
    HN:"0073CF FFFFFF", HR:"FF0000 FFFFFF 171796", HT:"00209F D21034 FFFFFF", HU:"CD2A3E FFFFFF 436F4D",
    ID:"FF0000 FFFFFF", IE:"169B62 FFFFFF FF883E", IL:"FFFFFF 0038B8", IN:"FF9933 FFFFFF 138808 000080",
    IQ:"CE1126 FFFFFF 000000 007A3D", IR:"239F40 FFFFFF DA0000", IS:"02529C FFFFFF DC1E35", IT:"009246 FFFFFF CE2B37",
    JM:"009B3A FED100 000000", JO:"000000 FFFFFF 007A3D CE1126", JP:"FFFFFF BC002D", KE:"000000 BB0000 006600 FFFFFF",
    KG:"E8112D FFEF00", KH:"032EA1 E00025 FFFFFF", KI:"CE1126 FFD700 003F87 FFFFFF", KM:"FFC61E FFFFFF CE1126 3A75C4",
    KN:"009E49 FCD116 000000 CE1126", KP:"024FA2 ED1C27 FFFFFF", KR:"FFFFFF CD2E3A 0047A0 000000", KW:"007A3D FFFFFF CE1126 000000",
    KY:"012169 FFFFFF C8102E", KZ:"00AFCA FEC50C", LA:"CE1126 002868 FFFFFF", LB:"ED1C24 FFFFFF 00A651",
    LC:"66CCFF FCD116 000000 FFFFFF", LI:"002B7F CE1126 FFD83D", LK:"FFBE29 8D153A 00534E EB7400", LR:"BF0A30 FFFFFF 002868",
    LS:"00209F FFFFFF 009543 000000", LT:"FDB913 006A44 C1272D", LU:"ED2939 FFFFFF 00A1DE", LV:"9E3039 FFFFFF",
    LY:"E70013 000000 239E46 FFFFFF", MA:"C1272D 006233", MC:"CE1126 FFFFFF", MD:"0046AE FFD200 CC092F",
    ME:"C40308 D4AF3A", MG:"FFFFFF FC3D32 007E3A", MH:"003893 FFFFFF DD7500", MK:"D20000 FFE600",
    ML:"14B53A FCD116 CE1126", MM:"FECB00 34B233 EA2839 FFFFFF", MN:"C4272F 015197 F9CF02", MO:"00785E FFFFFF FBD116",
    MQ:"002395 FFFFFF ED2939", MR:"006233 FFC400 D01C1F", MT:"FFFFFF CF142B", MU:"EA2839 1A206D FFD500 00A551",
    MV:"D21034 007E3A FFFFFF", MW:"000000 CE1126 339E35", MX:"006847 FFFFFF CE1126", MY:"CC0001 FFFFFF 010066 FFCC00",
    MZ:"007168 000000 FCE100 D21034", NA:"003580 D21034 009543 FFCE00", NC:"0035AD ED4135 009543 FAE600", NE:"E05206 FFFFFF 0DB02B",
    NG:"008751 FFFFFF", NI:"0067C6 FFFFFF", NL:"AE1C28 FFFFFF 21468B", NO:"BA0C2F FFFFFF 00205B",
    NP:"DC143C 003893 FFFFFF", NR:"002B7F FFC61E FFFFFF", NZ:"012169 FFFFFF C8102E", OM:"DB161B FFFFFF 008000",
    PA:"FFFFFF DA121A 072357", PE:"D91023 FFFFFF", PF:"CE1126 FFFFFF F7D116", PG:"000000 CE1126 FCD116",
    PH:"0038A8 CE1126 FFFFFF FCD116", PK:"01411C FFFFFF", PL:"FFFFFF DC143C", PR:"ED0000 FFFFFF 0050F0",
    PS:"000000 FFFFFF 009736 EE2A35", PT:"006600 FF0000 FFFF00", PW:"0099FF FFFF00", PY:"D52B1E FFFFFF 0038A8",
    QA:"8A1538 FFFFFF", RE:"002395 FFFFFF ED2939", RO:"002B7F FCD116 CE1126", RS:"C6363C 0C4076 FFFFFF",
    RU:"FFFFFF 0039A6 D52B1E", RW:"00A1DE FAD201 20603D", SA:"006C35 FFFFFF", SB:"0051BA 215B33 FCD116 FFFFFF",
    SC:"003F87 FCD856 D62828 FFFFFF 007A3D", SD:"D21034 FFFFFF 000000 007229", SE:"006AA7 FECC00", SG:"EF3340 FFFFFF",
    SI:"FFFFFF 005DA4 ED1C24", SK:"FFFFFF 0B4EA2 EE1C25", SL:"1EB53A FFFFFF 0072C6", SM:"FFFFFF 5EB6E4",
    SN:"00853F FDEF42 E31B23", SO:"4189DD FFFFFF", SR:"377E3F FFFFFF B40A2D ECC81D", SS:"000000 DA121A 078930 0F47AF FCDD09",
    ST:"12AD2B FFCE00 D21034 000000", SV:"0047AB FFFFFF", SY:"CE1126 FFFFFF 000000 007A3D", SZ:"3E5EB9 FFD900 B10C0C 000000",
    TD:"002664 FECB00 C60C30", TG:"006A4E FFCE00 D21034 FFFFFF", TH:"A51931 F4F5F8 2D2A4A", TJ:"CC0000 FFFFFF 006600 F8C300",
    TL:"DC241F FFC726 000000 FFFFFF", TM:"00843D FFFFFF D22630", TN:"E70013 FFFFFF", TO:"C10000 FFFFFF",
    TR:"E30A17 FFFFFF", TT:"CE1126 FFFFFF 000000", TV:"012169 FFCE00 5B97B1", TW:"FE0000 000095 FFFFFF",
    TZ:"1EB53A FCD116 000000 00A3DD", UA:"0057B7 FFD700", UG:"000000 FCDC04 D90000", US:"B22234 FFFFFF 3C3B6E",
    UY:"FFFFFF 0038A8 FCD116", UZ:"0099B5 FFFFFF 1EB53A CE1126", VC:"009E60 FCD116 0072C6", VE:"FFCC00 00247D CF142B",
    VI:"FFFFFF F4C430 0021A9", VN:"DA251D FFFF00", VU:"D21034 009543 000000 FDCE12", WS:"CE1126 002B7F FFFFFF",
    YE:"CE1126 FFFFFF 000000", ZA:"007A4D FFB612 DE3831 002395 000000 FFFFFF", ZM:"198A00 DE2010 000000 EF7D00", ZW:"006400 FFD200 D40000 000000",
  };

  // which landscape goes with which country (anything not listed gets the old town)
  const REGION = {
    mountains: "AD AM AT AZ BO BT CH CL CO EC GE KG LI NP NZ PE TJ AF",
    beach: "AG AI AS AU AW BB BM BR BS CK CU CV CW DM DO FJ FM GD GP GU HT JM KI KM KN KY LC MH MQ MU MV NC NR PF PR PW RE SB SC ST TO TT TV VC VI VU WS",
    desert: "AE BH DJ DZ EG EH ER IL IQ IR JO KW LB LY MA MR ML NE OM PK PS QA SA SD SY TD TN YE",
    cactus: "MX",
    savanna: "AO BF BI BJ BW CF CI CM ET GH GM GN GW KE LR LS MW MZ NA NG RW SL SN SO SS SZ TG TZ UG ZA ZM ZW MG",
    jungle: "CD CG GA GQ GF GY SR PG GT HN NI SV BZ CR PA VE LA ID PH TL",
    temple: "CN JP KR KP TW MO VN TH KH MM LK IN BD",
    skyline: "US SG HK MY",
    plains: "AR UY PY MN KZ UZ TM",
    aurora: "IS NO SE FI DK GL FO CA EE",
  };
  const SCENE_OF = {};
  for (const [s, list] of Object.entries(REGION)) list.split(" ").forEach(c => SCENE_OF[c] = s);

  const hex = h => "#" + h;
  const flag = cc => (FLAGS[cc] || "").split(" ").filter(Boolean).map(hex);

  // ---------------------------------------------------------------- scenes
  // g = {P, line, hash, W, H, ctx}; each draws sky, far land and the ground line
  const sky = (g, top, bottom, a, b) => {           // a banded gradient from a to b
    const n = 8, A = a.match(/\w\w/g).map(x => parseInt(x, 16)), B = b.match(/\w\w/g).map(x => parseInt(x, 16));
    for (let i = 0; i < n; i++){
      const t = i / (n - 1), c = A.map((v, k) => Math.round(v + (B[k] - v) * t));
      const y0 = Math.round(top + (bottom - top) * i / n), y1 = Math.round(top + (bottom - top) * (i + 1) / n);
      g.P(0, y0, g.W, y1 - y0 + 1, `rgb(${c.join(",")})`);
    }
  };
  const stars = (g, floorY, beat, live, n) => {
    for (let i = 0; i < n; i++){
      const x = g.hash(i, 31) * g.W | 0, y = g.hash(i, 17) * (floorY - 30) | 0;
      g.P(x, y, 1, 1, live && g.hash(i, beat) < .2 ? "#fff" : "rgba(255,255,255,.35)");
    }
  };
  const disc = (g, x, y, r, c) => { for (let yy = -r; yy <= r; yy++){ const w = Math.round(Math.sqrt(r * r - yy * yy)); g.P(x - w, y + yy, 2 * w + 1, 1, c); } };
  const ground = (g, floorY, c, c2) => { g.P(0, floorY - 4, g.W, g.H - floorY + 4, c); for (let x = 0; x < g.W; x += 5) g.P(x, floorY - 4, 3, 1, c2); };
  const palm = (g, x, y, h, c, sway) => {
    g.line(x, y, x + 2 + sway, y - h, 2, "#3b2a1c");
    const tx = x + 2 + sway, ty = y - h;
    [[-9, 2], [-6, 5], [9, 2], [6, 5], [0, -4], [-4, -2], [4, -2]].forEach(([dx, dy]) => g.line(tx, ty, tx + dx, ty + dy, 1, c));
  };

  const SCENES = {
    mountains(g, s){
      sky(g, 0, s.floorY, "1b2a4a", "6b84b0");
      disc(g, Math.round(g.W * .8), Math.round(s.floorY * .22), 6, "#f3e6b0");
      [[.1, 38, "#3e4f6e"], [.35, 46, "#4a5d80"], [.62, 40, "#3e4f6e"], [.9, 34, "#475a7a"]].forEach(([fx, h, c]) => {
        const x0 = Math.round(g.W * fx);
        for (let y = 0; y < h; y++){ const w = Math.round(y * 1.3); g.P(x0 - w, s.floorY - 8 - h + y, 2 * w + 1, 1, c); }
        for (let y = 0; y < 7; y++){ const w = Math.round(y * 1.3); g.P(x0 - w, s.floorY - 8 - h + y, 2 * w + 1, 1, "#eef2f8"); }   // snow
      });
      const bx = ((s.beat * 3) % (g.W + 30)) - 15, by = Math.round(s.floorY * .3);          // a big bird gliding
      g.P(bx, by, 1, 1, "#111"); g.P(bx - 4, by - (s.live && s.beat & 1 ? 1 : 0), 4, 1, "#111"); g.P(bx + 1, by - (s.live && s.beat & 1 ? 1 : 0), 4, 1, "#111");
      ground(g, s.floorY, "#2c3b2a", "#3c5236");
    },
    beach(g, s){
      sky(g, 0, s.floorY - 14, "2b7fd0", "ffcf8a");
      disc(g, Math.round(g.W * .78), Math.round(s.floorY * .35), 8, s.onBeat ? "#fff4c2" : "#ffe08a");
      for (let y = s.floorY - 14; y < s.floorY - 4; y += 2)                                 // sea, waves move to the beat
        for (let x = ((y + s.beat) % 6) - 6; x < g.W; x += 6) g.P(x, y, 4, 1, y % 4 ? "#1f6fb5" : "#3b8fd6");
      g.P(0, s.floorY - 14, g.W, 1, "#9bd3ff");
      ground(g, s.floorY, "#e3c98c", "#f0dcaa");
      const sw = s.live ? (s.beat & 1 ? 1 : -1) : 0;
      palm(g, Math.round(g.W * .08), s.floorY - 4, 26, "#2f8a3a", sw); palm(g, Math.round(g.W * .9), s.floorY - 4, 30, "#2f8a3a", -sw);
    },
    desert(g, s){
      sky(g, 0, s.floorY, "0f1838", "e08a4a");
      stars(g, s.floorY * .5, s.beat, s.live, 20);
      disc(g, Math.round(g.W * .2), Math.round(s.floorY * .2), 5, "#f6efd6"); disc(g, Math.round(g.W * .2) + 2, Math.round(s.floorY * .2) - 1, 4, "rgb(30,40,80)");
      for (let x = 0; x < g.W; x++){                                                         // dunes
        const h = Math.round(6 + 4 * Math.sin(x / 15) + 3 * Math.sin(x / 6 + 2));
        g.P(x, s.floorY - 4 - h, 1, h, x % 7 ? "#c98a46" : "#b97a3a");
      }
      const dx = Math.round(g.W * .82), dy = s.floorY - 12;                                  // a domed house, its window lit on the beat
      g.P(dx - 8, dy - 10, 16, 10, "#7a4e2a"); disc(g, dx, dy - 11, 5, "#8a5a31"); g.P(dx - 1, dy - 6, 2, 3, s.onBeat ? "#ffd56a" : "#d49a3a");
      palm(g, Math.round(g.W * .1), s.floorY - 6, 24, "#2e6b34", 0); palm(g, Math.round(g.W * .93), s.floorY - 6, 20, "#2e6b34", 0);
      ground(g, s.floorY, "#b97a3a", "#d39a5a");
    },
    cactus(g, s){
      SCENES.desert(g, s);
      [[.06, 16], [.94, 20], [.73, 12]].forEach(([fx, h]) => {
        const x = Math.round(g.W * fx), y = s.floorY - 5;
        g.P(x, y - h, 3, h, "#2f7a3c"); g.P(x - 4, y - h + 6, 4, 2, "#2f7a3c"); g.P(x - 4, y - h + 2, 2, 5, "#2f7a3c");
        g.P(x + 3, y - h + 8, 4, 2, "#2f7a3c"); g.P(x + 5, y - h + 4, 2, 5, "#2f7a3c");
      });
    },
    savanna(g, s){
      sky(g, 0, s.floorY, "3a1d4a", "ff9a3c");
      disc(g, Math.round(g.W * .5), s.floorY - 18, 16, s.onBeat ? "#ffd27a" : "#ffb85a");
      for (let x = 0; x < g.W; x++) g.P(x, s.floorY - 10 - Math.round(2 * Math.sin(x / 13)), 1, 8, "#5a3a22");
      const acacia = (x, h) => { g.line(x, s.floorY - 8, x, s.floorY - 8 - h, 2, "#1d120c");
        g.P(x - 12, s.floorY - 10 - h, 25, 3, "#1d120c"); g.P(x - 8, s.floorY - 12 - h, 17, 2, "#1d120c"); };
      acacia(Math.round(g.W * .12), 16); acacia(Math.round(g.W * .88), 20);
      const gx = Math.round(g.W * .72), gy = s.floorY - 9;                                    // a tall animal far away, its head bobs
      g.P(gx, gy - 10, 6, 4, "#1d120c"); g.P(gx, gy - 6, 1, 6, "#1d120c"); g.P(gx + 5, gy - 6, 1, 6, "#1d120c");
      g.P(gx + 5, gy - 20 + (s.live && s.beat & 1 ? 1 : 0), 1, 10, "#1d120c"); g.P(gx + 5, gy - 21 + (s.live && s.beat & 1 ? 1 : 0), 3, 2, "#1d120c");
      ground(g, s.floorY, "#7a5a2a", "#9a7a3a");
    },
    jungle(g, s){
      sky(g, 0, s.floorY, "0f3a2a", "4f8a5a");
      for (let i = 0; i < 14; i++){                                                          // layers of leaves
        const x = Math.round(g.hash(i, 3) * g.W), y = Math.round(s.floorY * (.2 + g.hash(i, 8) * .5)), r = 6 + (g.hash(i, 5) * 8 | 0);
        disc(g, x, y, r, i % 2 ? "#1f5a32" : "#2a6e3c");
      }
      for (let i = 0; i < 7; i++){ const x = Math.round(g.W * (i + .5) / 7); g.line(x, 0, x + (i % 2 ? 2 : -2), Math.round(s.floorY * .4), 1, "#2e5a24"); }   // vines
      const fl = [["#ff4a6a", 3], ["#ffd84a", 9], ["#ff8a2a", 5]];                            // flowers blink on the beat
      fl.forEach(([c, k], i) => { if (!s.live || g.hash(i, s.beat) < .7) g.P(Math.round(g.hash(k, 2) * g.W), Math.round(s.floorY * (.3 + g.hash(k, 4) * .4)), 2, 2, c); });
      ground(g, s.floorY, "#1f3a1a", "#2f5a24");
    },
    temple(g, s){
      sky(g, 0, s.floorY, "1a1030", "a04a5a");
      disc(g, Math.round(g.W * .82), Math.round(s.floorY * .25), 7, "#f6e3c2");
      const roof = (x, y, w, c) => { g.P(x - w, y, 2 * w, 2, c); g.P(x - w - 2, y - 1, 3, 1, c); g.P(x + w - 1, y - 1, 3, 1, c); };
      const tx = Math.round(g.W * .14), ty = s.floorY - 6;                                    // a tiered roof tower
      [[14, 0], [11, 9], [8, 17], [5, 24]].forEach(([w, dy]) => { g.P(tx - w + 3, ty - dy - 7, 2 * w - 6, 7, "#5a2a2a"); roof(tx, ty - dy - 9, w, "#2a1414"); });
      g.P(tx, ty - 38, 1, 5, "#2a1414");
      for (let i = 0; i < 5; i++){                                                            // lanterns sway to the beat
        const x = Math.round(g.W * (.32 + i * .09)), y = Math.round(s.floorY * .22) + (i % 2) * 3 + (s.live && (s.beat + i) & 1 ? 1 : 0);
        g.P(x, y - 4, 1, 4, "#3a2a2a"); g.P(x - 2, y, 5, 5, s.onBeat ? "#ffb04a" : "#e0602a"); g.P(x - 1, y + 5, 3, 1, "#ffd27a");
      }
      g.line(Math.round(g.W * .3), Math.round(s.floorY * .2), Math.round(g.W * .7), Math.round(s.floorY * .2), 1, "#3a2a2a");
      ground(g, s.floorY, "#2a1a1a", "#3a2626");
    },
    skyline(g, s){
      sky(g, 0, s.floorY, "070b1f", "2a2f5f");
      stars(g, s.floorY * .5, s.beat, s.live, 18);
      for (let i = 0, x = 0; x < g.W; i++){                                                  // towers with windows that light up
        const w = 8 + (g.hash(i, 6) * 10 | 0), h = 14 + (g.hash(i, 9) * 40 | 0), y = s.floorY - 4 - h;
        g.P(x, y, w, h, i % 2 ? "#141833" : "#1b2045");
        for (let wy = y + 3; wy < s.floorY - 6; wy += 4) for (let wx = x + 2; wx < x + w - 2; wx += 3)
          if (g.hash(wx * 7 + wy, s.live ? s.beat >> 1 : 0) < .35) g.P(wx, wy, 1, 2, "#ffd56a");
        x += w + 1;
      }
      ground(g, s.floorY, "#0d0f1f", "#1b1f3a");
    },
    plains(g, s){
      sky(g, 0, s.floorY, "2a6fbf", "bfe3ff");
      disc(g, Math.round(g.W * .2), Math.round(s.floorY * .25), 7, "#fff3b0");
      [[.6, .2, 20], [.35, .32, 14]].forEach(([fx, fy, w]) => { const x = ((Math.round(g.W * fx) + s.beat) % (g.W + 30)) - 15, y = Math.round(s.floorY * fy);
        g.P(x, y, w, 3, "#f4f8ff"); g.P(x + 3, y - 2, w - 7, 2, "#f4f8ff"); });
      for (let x = 0; x < g.W; x++) g.P(x, s.floorY - 9 - Math.round(1.5 * Math.sin(x / 21)), 1, 6, "#6a9a3a");
      for (let x = 2; x < g.W; x += 9){ g.P(x, s.floorY - 12, 1, 7, "#6a4a2a"); }            // a fence
      g.P(0, s.floorY - 10, g.W, 1, "#6a4a2a");
      ground(g, s.floorY, "#5a8a2a", "#7aaa3a");
    },
    aurora(g, s){
      sky(g, 0, s.floorY, "040a18", "0f2238");
      stars(g, s.floorY * .6, s.beat, s.live, 30);
      for (let x = 0; x < g.W; x++){                                                         // northern lights ripple with the beat
        const y = Math.round(s.floorY * .25 + 6 * Math.sin(x / 14 + s.beat * .5) + 3 * Math.sin(x / 5));
        g.ctx.globalAlpha = .55; g.P(x, y, 1, 10, x % 3 ? "#3cff9a" : "#7affc8");
        g.ctx.globalAlpha = .25; g.P(x, y + 10, 1, 8, "#5a6aff"); g.ctx.globalAlpha = 1;
      }
      [[.15, 22], [.85, 26]].forEach(([fx, h]) => { const x0 = Math.round(g.W * fx);       // snowy peaks by a fjord
        for (let y = 0; y < h; y++){ const w = Math.round(y * 1.1); g.P(x0 - w, s.floorY - 8 - h + y, 2 * w + 1, 1, y < 5 ? "#e8f0ff" : "#2a3a52"); } });
      g.P(0, s.floorY - 8, g.W, 4, "#0a1a2e"); for (let x = (s.beat % 4); x < g.W; x += 7) g.P(x, s.floorY - 7, 3, 1, "#2a4a6e");
      ground(g, s.floorY, "#dfe8f4", "#ffffff");
    },
    oldtown(g, s){
      sky(g, 0, s.floorY, "1a2044", "c07a5a");
      disc(g, Math.round(g.W * .8), Math.round(s.floorY * .22), 6, "#f6ecd0");
      for (let i = 0, x = 0; x < g.W; i++){                                                  // pitched roofs, a few towers and spires
        const w = 10 + (g.hash(i, 2) * 8 | 0), h = 12 + (g.hash(i, 4) * 14 | 0), y = s.floorY - 4 - h;
        const c = ["#4a3a4a", "#5a4048", "#463c52"][i % 3];
        g.P(x, y, w, h, c);
        for (let k = 0; k < (w >> 1); k++) g.P(x + k, y - (w >> 1) + k, w - 2 * k, 1, "#7a3a32");   // roof
        if (g.hash(i, 7) < .25){ g.P(x + (w >> 1) - 1, y - (w >> 1) - 10, 3, 10, c); g.P(x + (w >> 1), y - (w >> 1) - 14, 1, 4, c); }
        for (let wy = y + 3; wy < s.floorY - 7; wy += 5) for (let wx = x + 2; wx < x + w - 2; wx += 4)
          g.P(wx, wy, 2, 2, s.live && g.hash(wx + wy, s.beat >> 1) < .4 ? "#ffd27a" : "#2a2230");
        x += w;
      }
      ground(g, s.floorY, "#3a3238", "#4a4048");
    },
  };

  // bunting across the top: little flags in the country's colors, swinging to the beat
  function bunting(g, s, cols){
    const y0 = Math.max(4, s.under || Math.round(s.floorY * .1)), sag = 6;      // just under the song banner
    for (let x = 0; x < g.W; x++) g.P(x, y0 + Math.round(sag * Math.sin(Math.PI * x / g.W)), 1, 1, "#ddd");
    for (let i = 0, x = 3; x < g.W - 4; i++, x += 7){
      const y = y0 + Math.round(sag * Math.sin(Math.PI * x / g.W)) + 1, c = cols[i % cols.length];
      const sw = s.live && (s.beat + i) & 1 ? 1 : 0;
      for (let r = 0; r < 5; r++) g.P(x + (r >> 1) + (r > 2 ? sw : 0), y + r, 5 - r, 1, c);
    }
  }

  window.VDWorld = {
    has: cc => !!FLAGS[cc],
    colors: flag,
    sceneOf: cc => SCENE_OF[cc] || "oldtown",
    draw(cc, g, s){
      const name = SCENE_OF[cc] || "oldtown";
      SCENES[name](g, s);
      bunting(g, s, flag(cc));
    },
  };
})();
