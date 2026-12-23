#!/usr/bin/env python3
"""
Generate dual-theme (Dark Obsidian Neon + Light Frosted Blueprint) Cyberpunk HUD SVGs
and sync dynamic blocks in README.md.

Standard-library only so GitHub Actions runs it cleanly in <2 seconds with zero dependencies.
Generates (for both `dark` and `light` modes):
  - assets/hud/{mode}/hero.svg
  - assets/hud/{mode}/pipeline.svg
  - assets/hud/{mode}/section-*.svg
  - assets/hud/{mode}/footer.svg
  - assets/projects/{mode}/card-*.svg
  - assets/blog/{mode}/post-*.svg
"""

from __future__ import annotations

import datetime as dt
import email.utils
import html
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README_PATH = ROOT / "README.md"

USERNAME = os.environ.get("GITHUB_USERNAME", "junqingyongyuanbusi")
RSS_URL = "https://jqbg.030802.xyz/rss.xml"
USER_AGENT = "Mozilla/5.0 (compatible; JunqingProfileHUD/2.1; +https://github.com/junqingyongyuanbusi)"

FONT_MONO = "'SF Mono', 'JetBrains Mono', 'Fira Code', ui-monospace, Menlo, Consolas, monospace"
FONT_SANS = "'SF Pro Display', 'Inter', -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"

THEME_TOKENS: dict[str, dict[str, Any]] = {
    "dark": {
        "bg_0": "#060A15",
        "bg_1": "#0A1022",
        "bg_2": "#07131E",
        "card_bg_0": "#091020",
        "card_bg_1": "#0E172A",
        "blog_bg_0": "#080E1C",
        "blog_bg_1": "#0D1629",
        "pipe_bg_0": "#070C18",
        "pipe_bg_1": "#0B1325",
        "footer_bg_0": "#060B16",
        "footer_bg_1": "#0B1326",
        "surface": "#0B1222",
        "node_bg": "#0D1628",
        "pill_bg": "#0F172A",
        "bus_bg": "#091020",
        "border": "#1E293B",
        "divider": "#1E293B",
        "sec_line_mid": "#334155",
        "dot_matrix": "#334155",
        "text_primary": "#F8FAFC",
        "text_title": "#E2E8F0",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "text_dim": "#64748B",
        "text_faint": "#475569",
        "title_grad_0": "#F8FAFC",
        "title_grad_1": "#E0F2FE",
        "title_grad_2": "#67E8F9",
        "callsign_text": "#7DD3FC",
        "cyan": "#22D3EE",
        "cyan_soft": "#67E8F9",
        "sky": "#38BDF8",
        "indigo": "#6366F1",
        "violet": "#A855F7",
        "violet_soft": "#C084FC",
        "rose": "#F43F5E",
        "rose_soft": "#FB7185",
        "emerald": "#10B981",
        "emerald_soft": "#34D399",
        "amber": "#F59E0B",
        "grid_fade": "#060A15",
        "grid_opacity": "0.11",
        "grid_h_opacity": "0.10",
        "glow_indigo_op": "0.28",
        "glow_cyan_op": "0.26",
        "scan_op": "0.22",
        "radar_sweep_op": "0.52",
        "sheen_op": "0.16",
        "node_stroke_op": "0.50",
        "chip_fill_op": "0.92",
    },
    "light": {
        "bg_0": "#F8FAFC",
        "bg_1": "#F1F5F9",
        "bg_2": "#EFF6FF",
        "card_bg_0": "#FFFFFF",
        "card_bg_1": "#F8FAFC",
        "blog_bg_0": "#FFFFFF",
        "blog_bg_1": "#F8FAFC",
        "pipe_bg_0": "#F8FAFC",
        "pipe_bg_1": "#F1F5F9",
        "footer_bg_0": "#F8FAFC",
        "footer_bg_1": "#EFF6FF",
        "surface": "#FFFFFF",
        "node_bg": "#FFFFFF",
        "pill_bg": "#F1F5F9",
        "bus_bg": "#FFFFFF",
        "border": "#CBD5E1",
        "divider": "#E2E8F0",
        "sec_line_mid": "#CBD5E1",
        "dot_matrix": "#94A3B8",
        "text_primary": "#0F172A",
        "text_title": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#475569",
        "text_dim": "#64748B",
        "text_faint": "#94A3B8",
        "title_grad_0": "#0F172A",
        "title_grad_1": "#1E293B",
        "title_grad_2": "#0284C7",
        "callsign_text": "#0369A1",
        "cyan": "#0284C7",
        "cyan_soft": "#0369A1",
        "sky": "#0284C7",
        "indigo": "#4F46E5",
        "violet": "#7C3AED",
        "violet_soft": "#6D28D9",
        "rose": "#E11D48",
        "rose_soft": "#BE123C",
        "emerald": "#059669",
        "emerald_soft": "#047857",
        "amber": "#D97706",
        "grid_fade": "#F8FAFC",
        "grid_opacity": "0.14",
        "grid_h_opacity": "0.12",
        "glow_indigo_op": "0.12",
        "glow_cyan_op": "0.13",
        "scan_op": "0.14",
        "radar_sweep_op": "0.34",
        "sheen_op": "0.14",
        "node_stroke_op": "0.42",
        "chip_fill_op": "0.96",
    },
}

PROJECTS: list[dict[str, Any]] = [
    {
        "id": "card-1",
        "repo": "telegram-cloud-control",
        "title": "telegram-cloud-control",
        "url": f"https://github.com/{USERNAME}/telegram-cloud-control",
        "accent_key": "cyan",
        "lang": "Python",
        "lang_color": "#3572A5",
        "line1": "Multi-account Telegram ops console with MTProto lease",
        "line2": "scheduling, group intel, unified inbox & full audit trail.",
        "tags": ["Python", "FastAPI", "React", "PostgreSQL", "Redis"],
    },
    {
        "id": "card-2",
        "repo": "social-autopub",
        "title": "social-autopub",
        "url": f"https://github.com/{USERNAME}/social-autopub",
        "accent_key": "violet",
        "lang": "TypeScript",
        "lang_color": "#3178C6",
        "line1": "Notion-driven multilingual social content generation,",
        "line2": "human-in-the-loop review workbench & auto publishing.",
        "tags": ["TypeScript", "Next.js", "NestJS", "BullMQ"],
    },
    {
        "id": "card-3",
        "repo": "dm",
        "title": "dm // Social Reply Core",
        "url": f"https://github.com/{USERNAME}/dm",
        "accent_key": "rose",
        "lang": "Python",
        "lang_color": "#3572A5",
        "line1": "Multi-tenant AI auto-reply engine with Transactional",
        "line2": "Outbox, zero-duplicate delivery & safe human handoff.",
        "tags": ["Python", "FastAPI", "pgvector", "Dramatiq"],
    },
    {
        "id": "card-4",
        "repo": "vouch",
        "title": "vouch",
        "url": f"https://github.com/{USERNAME}/vouch",
        "accent_key": "amber",
        "lang": "Go",
        "lang_color": "#00ADD8",
        "line1": "Differential evidence verifier for agent-written code —",
        "line2": "single binary, local, deterministic, zero telemetry.",
        "tags": ["Go", "CLI", "AI Agents", "MCP"],
    },
    {
        "id": "card-5",
        "repo": "cfip-xboard-sync",
        "title": "cfip-xboard-sync",
        "url": f"https://github.com/{USERNAME}/cfip-xboard-sync",
        "accent_key": "emerald",
        "lang": "Python",
        "lang_color": "#3572A5",
        "line1": "Automated Cloudflare edge IP benchmarking, gray-cloud",
        "line2": "DNS maintenance & Xboard node synchronization.",
        "tags": ["Python", "Cloudflare", "DNS", "Automation"],
    },
    {
        "id": "card-6",
        "repo": None,
        "title": "JQBG // Tech Journal",
        "url": "https://jqbg.030802.xyz/",
        "accent_key": "sky",
        "lang": "Astro",
        "lang_color": "#FF5A03",
        "line1": "Personal blog & engineering field notes powered by Astro.",
        "line2": "等不是办法，干才有希望。— jqbg.030802.xyz",
        "tags": ["Astro", "TypeScript", "RSS", "Writing"],
    },
]


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def char_visual_units(ch: str) -> float:
    code = ord(ch)
    if (
        0x4E00 <= code <= 0x9FFF
        or 0x3000 <= code <= 0x303F
        or 0xFF00 <= code <= 0xFFEF
        or 0x3400 <= code <= 0x4DBF
    ):
        return 1.85
    if ch in "ilI1.,:;|!`' ":
        return 0.55
    if ch in "MW@#%&":
        return 1.25
    return 1.0


def truncate_visual(text: str, max_units: float) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    units = 0.0
    out: list[str] = []
    for ch in text:
        u = char_visual_units(ch)
        if units + u > max_units:
            return "".join(out).rstrip(" ，。、,;:-") + "…"
        out.append(ch)
        units += u
    return "".join(out)


def get_github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    try:
        out = subprocess.check_output(["gh", "auth", "token"], stderr=subprocess.DEVNULL, text=True).strip()
        return out or None
    except Exception:
        return None


def fetch_github_telemetry() -> dict[str, Any]:
    fallback = {
        "contributions": 225,
        "public_repos": 24,
        "stars": 6,
        "repo_stars": {},
    }
    token = get_github_token()
    if not token:
        return fallback

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            stargazerCount
            primaryLanguage { name color }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        user = data["data"]["user"]
        repos = user["repositories"]["nodes"] or []
        repo_stars = {r["name"]: int(r.get("stargazerCount", 0)) for r in repos if r}
        total_stars = sum(repo_stars.values())
        return {
            "contributions": int(user["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
            "public_repos": int(user["repositories"]["totalCount"]),
            "stars": total_stars,
            "repo_stars": repo_stars,
        }
    except Exception as exc:
        print(f"[warn] GitHub telemetry fetch failed, using fallback: {exc}")
        return fallback


def fetch_blog_posts(limit: int = 4) -> list[dict[str, str]]:
    req = urllib.request.Request(
        RSS_URL,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        posts: list[dict[str, str]] = []
        for item in root.findall(".//item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_raw = (item.findtext("pubDate") or "").strip()
            desc = (item.findtext("description") or "").strip()
            desc = re.sub(r"<[^>]+>", "", desc)
            date_str = "RECENT"
            if pub_raw:
                try:
                    parsed = email.utils.parsedate_to_datetime(pub_raw)
                    date_str = parsed.strftime("%Y-%m-%d")
                except Exception:
                    date_str = pub_raw[:16]
            if title and link:
                posts.append({"title": title, "link": link, "date": date_str, "desc": desc})
        return posts
    except Exception as exc:
        print(f"[warn] Blog RSS fetch failed: {exc}")
        return []


def build_hero_svg(telemetry: dict[str, Any], mode: str) -> str:
    t = THEME_TOKENS[mode]
    now_shanghai = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d")
    contribs = telemetry["contributions"]
    public_repos = telemetry["public_repos"]
    stars = telemetry["stars"]

    vp_x, vp_y = 450, 135
    grid_lines: list[str] = []
    for x_bottom in range(-180, 1081, 90):
        grid_lines.append(
            f'<line x1="{vp_x}" y1="{vp_y}" x2="{x_bottom}" y2="310" stroke="{t["cyan"]}" stroke-opacity="{t["grid_opacity"]}" stroke-width="1" />'
        )
    for y in [188, 206, 228, 255, 286]:
        grid_lines.append(
            f'<line x1="0" y1="{y}" x2="900" y2="{y}" stroke="{t["cyan"]}" stroke-opacity="{t["grid_h_opacity"]}" stroke-width="1" />'
        )
    grid_svg = "\n    ".join(grid_lines)

    glow_filter = ' filter="url(#neon-soft)"' if mode == "dark" else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="310" viewBox="0 0 900 310" fill="none">
  <defs>
    <linearGradient id="bg-grad-{mode}" x1="0" y1="0" x2="900" y2="310" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t["bg_0"]}"/>
      <stop offset="52%" stop-color="{t["bg_1"]}"/>
      <stop offset="100%" stop-color="{t["bg_2"]}"/>
    </linearGradient>
    <radialGradient id="glow-indigo-{mode}" cx="20%" cy="28%" r="50%">
      <stop offset="0%" stop-color="{t["indigo"]}" stop-opacity="{t["glow_indigo_op"]}"/>
      <stop offset="100%" stop-color="{t["indigo"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glow-cyan-{mode}" cx="84%" cy="54%" r="42%">
      <stop offset="0%" stop-color="{t["cyan"]}" stop-opacity="{t["glow_cyan_op"]}"/>
      <stop offset="100%" stop-color="{t["cyan"]}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="title-grad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t["title_grad_0"]}"/>
      <stop offset="55%" stop-color="{t["title_grad_1"]}"/>
      <stop offset="100%" stop-color="{t["title_grad_2"]}"/>
    </linearGradient>
    <linearGradient id="scan-beam-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["cyan"]}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t["cyan"]}" stop-opacity="{t["scan_op"]}"/>
      <stop offset="100%" stop-color="{t["cyan"]}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="radar-sweep-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t["cyan"]}" stop-opacity="{t["radar_sweep_op"]}"/>
      <stop offset="100%" stop-color="{t["cyan"]}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="grid-fade-{mode}" x1="0" y1="175" x2="0" y2="310" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t["grid_fade"]}" stop-opacity="1"/>
      <stop offset="38%" stop-color="{t["grid_fade"]}" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="{t["grid_fade"]}" stop-opacity="0"/>
    </linearGradient>
    <filter id="neon-cyan" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.8" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="neon-soft" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="1.6" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="frame-clip-{mode}">
      <rect x="2" y="2" width="896" height="306" rx="16"/>
    </clipPath>
    <clipPath id="grid-clip-{mode}">
      <rect x="2" y="180" width="896" height="128" rx="14"/>
    </clipPath>
  </defs>

  <style>
    .hud-mono {{ font-family: {FONT_MONO}; }}
    .hud-sans {{ font-family: {FONT_SANS}; }}

    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.35; transform: scale(0.82); }}
    }}
    @keyframes blinkCursor {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes glitchCyan {{
      0%, 88%, 100% {{ transform: translate(0, 0); opacity: 0; }}
      89% {{ transform: translate(-3px, -1px); opacity: 0.65; }}
      91% {{ transform: translate(2px, 1px); opacity: 0.40; }}
      93% {{ transform: translate(-2px, 0); opacity: 0.72; }}
      95% {{ transform: translate(0, 0); opacity: 0; }}
    }}
    @keyframes glitchRose {{
      0%, 88%, 100% {{ transform: translate(0, 0); opacity: 0; }}
      90% {{ transform: translate(3px, 1px); opacity: 0.60; }}
      92% {{ transform: translate(-2px, -1px); opacity: 0.38; }}
      94% {{ transform: translate(2px, 0); opacity: 0.65; }}
      96% {{ transform: translate(0, 0); opacity: 0; }}
    }}
    @keyframes spinCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes spinCCW {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
    @keyframes scanMove {{ 0% {{ transform: translateY(-40px); }} 100% {{ transform: translateY(340px); }} }}
    @keyframes eqBar1 {{ 0%,100% {{ height: 4px; y: 24px; }} 50% {{ height: 12px; y: 16px; }} }}
    @keyframes eqBar2 {{ 0%,100% {{ height: 11px; y: 17px; }} 50% {{ height: 5px; y: 23px; }} }}
    @keyframes eqBar3 {{ 0%,100% {{ height: 6px; y: 22px; }} 50% {{ height: 13px; y: 15px; }} }}
    @keyframes eqBar4 {{ 0%,100% {{ height: 10px; y: 18px; }} 50% {{ height: 4px; y: 24px; }} }}

    .online-dot {{ transform-box: fill-box; transform-origin: center; animation: pulseDot 2s ease-in-out infinite; }}
    .cursor {{ animation: blinkCursor 1.05s steps(1) infinite; }}
    .glitch-c {{ animation: glitchCyan 4.8s infinite; }}
    .glitch-r {{ animation: glitchRose 4.8s infinite; }}
    .ring-cw {{ transform-origin: 756px 146px; animation: spinCW 26s linear infinite; }}
    .ring-ccw {{ transform-origin: 756px 146px; animation: spinCCW 15s linear infinite; }}
    .radar-arm {{ transform-origin: 756px 146px; animation: spinCW 4.2s linear infinite; }}
    .scanline {{ animation: scanMove 6.5s linear infinite; }}
    .eq1 {{ animation: eqBar1 1.1s ease-in-out infinite; }}
    .eq2 {{ animation: eqBar2 0.85s ease-in-out infinite; }}
    .eq3 {{ animation: eqBar3 1.25s ease-in-out infinite; }}
    .eq4 {{ animation: eqBar4 0.95s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#frame-clip-{mode})">
    <rect x="2" y="2" width="896" height="306" rx="16" fill="url(#bg-grad-{mode})"/>
    <rect x="2" y="2" width="896" height="306" rx="16" fill="url(#glow-indigo-{mode})"/>
    <rect x="2" y="2" width="896" height="306" rx="16" fill="url(#glow-cyan-{mode})"/>

    <!-- Perspective Cyber Floor Grid -->
    <g clip-path="url(#grid-clip-{mode})">
      {grid_svg}
      <line x1="0" y1="184" x2="900" y2="184" stroke="{t["cyan"]}" stroke-width="1.4" stroke-opacity="0.40">
        <animate attributeName="y1" values="184;310" dur="3.4s" repeatCount="indefinite"/>
        <animate attributeName="y2" values="184;310" dur="3.4s" repeatCount="indefinite"/>
        <animate attributeName="stroke-opacity" values="0.06;0.40;0.08" dur="3.4s" repeatCount="indefinite"/>
      </line>
      <rect x="0" y="175" width="900" height="70" fill="url(#grid-fade-{mode})"/>
    </g>

    <!-- Subtle Vertical Scan Beam -->
    <rect class="scanline" x="0" y="0" width="900" height="34" fill="url(#scan-beam-{mode})"/>

    <!-- Top Telemetry Bar -->
    <line x1="28" y1="42" x2="872" y2="42" stroke="{t["divider"]}" stroke-width="1"/>
    <circle class="online-dot" cx="38" cy="24" r="4.5" fill="{t["emerald"]}"{glow_filter}/>
    <text x="51" y="28" fill="{t["emerald"]}" font-size="11" font-weight="700" letter-spacing="1.2" class="hud-mono">SYS.ONLINE</text>
    <text x="142" y="28" fill="{t["text_dim"]}" font-size="11" letter-spacing="1" class="hud-mono">// NODE: SHANGHAI_CN · UTC+8</text>

    <text x="580" y="28" fill="{t["text_faint"]}" font-size="10.5" letter-spacing="1" class="hud-mono">HUD_v2.6</text>
    <text x="652" y="28" fill="{t["text_dim"]}" font-size="10.5" letter-spacing="0.8" class="hud-mono">SYNC: {esc(now_shanghai)}</text>

    <!-- Mini Animated Signal Equalizer -->
    <g fill="{t["cyan"]}" opacity="0.85">
      <rect class="eq1" x="838" y="20" width="3" height="8" rx="1.2"/>
      <rect class="eq2" x="844" y="17" width="3" height="11" rx="1.2"/>
      <rect class="eq3" x="850" y="19" width="3" height="9" rx="1.2"/>
      <rect class="eq4" x="856" y="18" width="3" height="10" rx="1.2"/>
      <rect class="eq1" x="862" y="21" width="3" height="7" rx="1.2"/>
    </g>

    <!-- Left Main Identity & Glitch Title -->
    <text x="36" y="76" fill="{t["sky"]}" font-size="11.5" font-weight="700" letter-spacing="2.4" class="hud-mono">OPERATOR // @JUNQINGYONGYUANBUSI</text>

    <!-- Chromatic Glitch Ghost Layers -->
    <text x="36" y="132" fill="{t["cyan"]}" font-size="54" font-weight="800" letter-spacing="4" class="hud-sans glitch-c">JUNQING</text>
    <text x="36" y="132" fill="{t["rose"]}" font-size="54" font-weight="800" letter-spacing="4" class="hud-sans glitch-r">JUNQING</text>
    <!-- Primary Crisp Title -->
    <text x="36" y="132" fill="url(#title-grad-{mode})" font-size="54" font-weight="800" letter-spacing="4" class="hud-sans"{glow_filter}>JUNQING</text>

    <!-- Chinese Callsign Pill -->
    <rect x="336" y="96" width="66" height="28" rx="7" fill="{t["pill_bg"]}" stroke="{t["sky"]}" stroke-opacity="0.55" stroke-width="1"/>
    <text x="369" y="115" text-anchor="middle" fill="{t["callsign_text"]}" font-size="14" font-weight="700" class="hud-sans">珺清</text>

    <!-- Role Subtitle -->
    <text x="36" y="162" fill="{t["text_secondary"]}" font-size="14" font-weight="600" letter-spacing="1.4" class="hud-mono">AI AUTOMATION ENGINEER  ·  FULL-STACK BUILDER  ·  CLOUD-NATIVE OPS</text>

    <!-- Terminal Motto Prompt -->
    <rect x="36" y="178" width="562" height="32" rx="8" fill="{t["surface"]}" fill-opacity="{t["chip_fill_op"]}" stroke="{t["border"]}" stroke-width="1"/>
    <text x="48" y="198" fill="{t["cyan"]}" font-size="12.5" font-weight="700" class="hud-mono">&gt;_</text>
    <text x="72" y="198" fill="{t["text_primary"]}" font-size="12.5" font-weight="600" class="hud-sans">等不是办法，干才有希望。</text>
    <text x="234" y="198" fill="{t["text_dim"]}" font-size="12" class="hud-mono">// Shipping AI Agents &amp; Production Systems</text>
    <rect class="cursor" x="546" y="187" width="7.5" height="14" rx="1" fill="{t["cyan"]}"/>

    <!-- Right Holographic Telemetry Radar -->
    <g>
      <circle cx="756" cy="146" r="76" stroke="{t["border"]}" stroke-width="1" stroke-dasharray="3 5"/>
      <circle cx="756" cy="146" r="56" stroke="{t["cyan"]}" stroke-opacity="0.25" stroke-width="1"/>
      <circle cx="756" cy="146" r="34" stroke="{t["violet"]}" stroke-opacity="0.28" stroke-width="1"/>
      <line x1="674" y1="146" x2="838" y2="146" stroke="{t["border"]}" stroke-width="1"/>
      <line x1="756" y1="64" x2="756" y2="228" stroke="{t["border"]}" stroke-width="1"/>

      <circle class="ring-cw" cx="756" cy="146" r="68" stroke="{t["cyan"]}" stroke-opacity="0.58" stroke-width="2" stroke-dasharray="22 14 6 14"/>
      <circle class="ring-ccw" cx="756" cy="146" r="46" stroke="{t["violet"]}" stroke-opacity="0.62" stroke-width="2.2" stroke-dasharray="36 28 12 24"/>

      <g class="radar-arm">
        <path d="M 756 146 L 756 78 A 68 68 0 0 1 818 118 Z" fill="url(#radar-sweep-{mode})"/>
        <line x1="756" y1="146" x2="756" y2="78" stroke="{t["cyan"]}" stroke-width="1.8"{glow_filter}/>
      </g>

      <circle cx="786" cy="116" r="3" fill="{t["cyan"]}"{glow_filter}>
        <animate attributeName="opacity" values="0.2;1;0.2" dur="2.2s" repeatCount="indefinite"/>
      </circle>
      <circle cx="724" cy="172" r="2.8" fill="{t["violet"]}"{glow_filter}>
        <animate attributeName="opacity" values="1;0.25;1" dur="2.8s" repeatCount="indefinite"/>
      </circle>
      <circle cx="792" cy="166" r="2.5" fill="{t["emerald"]}"{glow_filter}>
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.9s" repeatCount="indefinite"/>
      </circle>

      <circle cx="756" cy="146" r="8" fill="{t["surface"]}" stroke="{t["cyan"]}" stroke-width="1.6"/>
      <circle class="online-dot" cx="756" cy="146" r="3.5" fill="{t["cyan"]}"{glow_filter}/>
    </g>

    <!-- Bottom Live Telemetry Strip (4 Metric Chips) -->
    <g transform="translate(36, 232)">
      <rect x="0" y="0" width="132" height="52" rx="10" fill="{t["surface"]}" fill-opacity="{t["chip_fill_op"]}" stroke="{t["border"]}" stroke-width="1"/>
      <line x1="12" y1="0" x2="54" y2="0" stroke="{t["cyan"]}" stroke-width="2.2"/>
      <text x="14" y="20" fill="{t["text_dim"]}" font-size="9.5" font-weight="600" letter-spacing="1" class="hud-mono">CONTRIB / 1Y</text>
      <text x="14" y="41" fill="{t["text_primary"]}" font-size="18" font-weight="700" class="hud-mono">{contribs}</text>
      <text x="64" y="40" fill="{t["cyan"]}" font-size="10" font-weight="600" class="hud-mono">EVENTS</text>

      <rect x="144" y="0" width="132" height="52" rx="10" fill="{t["surface"]}" fill-opacity="{t["chip_fill_op"]}" stroke="{t["border"]}" stroke-width="1"/>
      <line x1="156" y1="0" x2="198" y2="0" stroke="{t["violet"]}" stroke-width="2.2"/>
      <text x="158" y="20" fill="{t["text_dim"]}" font-size="9.5" font-weight="600" letter-spacing="1" class="hud-mono">PUBLIC REPOS</text>
      <text x="158" y="41" fill="{t["text_primary"]}" font-size="18" font-weight="700" class="hud-mono">{public_repos}</text>
      <text x="196" y="40" fill="{t["violet"]}" font-size="10" font-weight="600" class="hud-mono">ACTIVE</text>

      <rect x="288" y="0" width="132" height="52" rx="10" fill="{t["surface"]}" fill-opacity="{t["chip_fill_op"]}" stroke="{t["border"]}" stroke-width="1"/>
      <line x1="300" y1="0" x2="342" y2="0" stroke="{t["amber"]}" stroke-width="2.2"/>
      <text x="302" y="20" fill="{t["text_dim"]}" font-size="9.5" font-weight="600" letter-spacing="1" class="hud-mono">STARS EARNED</text>
      <text x="302" y="41" fill="{t["text_primary"]}" font-size="18" font-weight="700" class="hud-mono">{stars}</text>
      <text x="338" y="40" fill="{t["amber"]}" font-size="10" font-weight="600" class="hud-mono">★ OSS</text>

      <rect x="432" y="0" width="166" height="52" rx="10" fill="{t["surface"]}" fill-opacity="{t["chip_fill_op"]}" stroke="{t["border"]}" stroke-width="1"/>
      <line x1="444" y1="0" x2="494" y2="0" stroke="{t["emerald"]}" stroke-width="2.2"/>
      <text x="446" y="20" fill="{t["text_dim"]}" font-size="9.5" font-weight="600" letter-spacing="1" class="hud-mono">EXPERIENCE</text>
      <text x="446" y="41" fill="{t["text_primary"]}" font-size="16.5" font-weight="700" class="hud-mono">5+ YRS</text>
      <text x="516" y="40" fill="{t["emerald"]}" font-size="10" font-weight="600" class="hud-mono">OPS + AI</text>
    </g>

    <!-- HUD Corner Brackets -->
    <path d="M 14 34 L 14 14 L 34 14" stroke="{t["cyan"]}" stroke-width="2" stroke-linecap="round"/>
    <path d="M 866 14 L 886 14 L 886 34" stroke="{t["cyan"]}" stroke-width="2" stroke-linecap="round"/>
    <path d="M 14 276 L 14 296 L 34 296" stroke="{t["cyan"]}" stroke-width="2" stroke-linecap="round"/>
    <path d="M 866 296 L 886 296 L 886 276" stroke="{t["cyan"]}" stroke-width="2" stroke-linecap="round"/>
  </g>

  <rect x="2" y="2" width="896" height="306" rx="16" stroke="{t["border"]}" stroke-width="1.2"/>
</svg>
'''


def build_pipeline_svg(mode: str) -> str:
    t = THEME_TOKENS[mode]
    glow_filter = ' filter="url(#dot-glow)"' if mode == "dark" else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="224" viewBox="0 0 900 224" fill="none">
  <defs>
    <linearGradient id="pipe-bg-{mode}" x1="0" y1="0" x2="900" y2="224" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t["pipe_bg_0"]}"/>
      <stop offset="100%" stop-color="{t["pipe_bg_1"]}"/>
    </linearGradient>
    <linearGradient id="flow-grad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t["cyan"]}"/>
      <stop offset="35%" stop-color="{t["violet"]}"/>
      <stop offset="70%" stop-color="{t["rose"]}"/>
      <stop offset="100%" stop-color="{t["emerald"]}"/>
    </linearGradient>
    <filter id="dot-glow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.8" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    .mono {{ font-family: {FONT_MONO}; }}
    .sans {{ font-family: {FONT_SANS}; }}
    @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    .pdot {{ animation: pulse 2s ease-in-out infinite; }}
  </style>

  <rect x="1.5" y="1.5" width="897" height="221" rx="14" fill="url(#pipe-bg-{mode})" stroke="{t["border"]}" stroke-width="1.2"/>

  <g fill="{t["dot_matrix"]}" opacity="0.28">
    <circle cx="40" cy="48" r="1"/><circle cx="120" cy="48" r="1"/><circle cx="200" cy="48" r="1"/><circle cx="280" cy="48" r="1"/>
    <circle cx="360" cy="48" r="1"/><circle cx="440" cy="48" r="1"/><circle cx="520" cy="48" r="1"/><circle cx="600" cy="48" r="1"/>
    <circle cx="680" cy="48" r="1"/><circle cx="760" cy="48" r="1"/><circle cx="840" cy="48" r="1"/>
  </g>

  <!-- Header -->
  <text x="24" y="29" fill="{t["text_muted"]}" font-size="11" font-weight="600" letter-spacing="1.4" class="mono">ARCHITECTURE_MESH // AUTONOMOUS PRODUCTION PIPELINE</text>
  <rect x="774" y="14" width="102" height="22" rx="11" fill="{t["pill_bg"]}" stroke="{t["cyan"]}" stroke-opacity="0.48" stroke-width="1"/>
  <circle class="pdot" cx="788" cy="25" r="3.5" fill="{t["cyan"]}"{glow_filter}/>
  <text x="798" y="29" fill="{t["cyan_soft"]}" font-size="10" font-weight="700" letter-spacing="1" class="mono">LIVE FLOW</text>
  <line x1="24" y1="43" x2="876" y2="43" stroke="{t["divider"]}" stroke-width="1"/>

  <!-- Horizontal Conduit Tracks -->
  <line x1="202" y1="108" x2="246" y2="108" stroke="{t["cyan"]}" stroke-opacity="0.40" stroke-width="2"/>
  <line x1="424" y1="108" x2="468" y2="108" stroke="{t["violet"]}" stroke-opacity="0.40" stroke-width="2"/>
  <line x1="646" y1="108" x2="690" y2="108" stroke="{t["rose"]}" stroke-opacity="0.40" stroke-width="2"/>

  <!-- Arrow Chevrons -->
  <path d="M 239 103 L 245 108 L 239 113" stroke="{t["cyan"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 461 103 L 467 108 L 461 113" stroke="{t["violet"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 683 103 L 689 108 L 683 113" stroke="{t["rose"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Animated Data Pulses -->
  <circle r="3.6" fill="{t["cyan"]}"{glow_filter}>
    <animateMotion dur="1.3s" repeatCount="indefinite" path="M 202 108 L 246 108"/>
  </circle>
  <circle r="3.6" fill="{t["violet"]}" opacity="0"{glow_filter}>
    <animateMotion dur="1.3s" begin="0.4s" repeatCount="indefinite" path="M 424 108 L 468 108"/>
    <set attributeName="opacity" to="1" begin="0.4s"/>
  </circle>
  <circle r="3.6" fill="{t["rose"]}" opacity="0"{glow_filter}>
    <animateMotion dur="1.3s" begin="0.8s" repeatCount="indefinite" path="M 646 108 L 690 108"/>
    <set attributeName="opacity" to="1" begin="0.8s"/>
  </circle>

  <!-- Node 01 -->
  <g transform="translate(24, 62)">
    <rect width="178" height="92" rx="11" fill="{t["node_bg"]}" stroke="{t["cyan"]}" stroke-opacity="{t["node_stroke_op"]}" stroke-width="1.2"/>
    <rect x="0" y="0" width="178" height="4" rx="2" fill="{t["cyan"]}"/>
    <text x="14" y="24" fill="{t["cyan"]}" font-size="10" font-weight="700" letter-spacing="1.2" class="mono">01 // INGEST</text>
    <text x="14" y="45" fill="{t["text_primary"]}" font-size="13.5" font-weight="700" class="sans">Signal &amp; Intel</text>
    <text x="14" y="65" fill="{t["text_muted"]}" font-size="10.5" class="mono">Notion · RSS · Web</text>
    <text x="14" y="80" fill="{t["text_dim"]}" font-size="10" class="mono">MTProto · Crawl4AI</text>
  </g>

  <!-- Node 02 -->
  <g transform="translate(246, 62)">
    <rect width="178" height="92" rx="11" fill="{t["node_bg"]}" stroke="{t["violet"]}" stroke-opacity="{t["node_stroke_op"]}" stroke-width="1.2"/>
    <rect x="0" y="0" width="178" height="4" rx="2" fill="{t["violet"]}"/>
    <text x="14" y="24" fill="{t["violet_soft"]}" font-size="10" font-weight="700" letter-spacing="1.2" class="mono">02 // ORCHESTRATE</text>
    <text x="14" y="45" fill="{t["text_primary"]}" font-size="13.5" font-weight="700" class="sans">AI Agent Core</text>
    <text x="14" y="65" fill="{t["text_muted"]}" font-size="10.5" class="mono">LLM · Structured JSON</text>
    <text x="14" y="80" fill="{t["text_dim"]}" font-size="10" class="mono">LangGraph · pgvector</text>
  </g>

  <!-- Node 03 -->
  <g transform="translate(468, 62)">
    <rect width="178" height="92" rx="11" fill="{t["node_bg"]}" stroke="{t["rose"]}" stroke-opacity="{t["node_stroke_op"]}" stroke-width="1.2"/>
    <rect x="0" y="0" width="178" height="4" rx="2" fill="{t["rose"]}"/>
    <text x="14" y="24" fill="{t["rose_soft"]}" font-size="10" font-weight="700" letter-spacing="1.2" class="mono">03 // DISPATCH</text>
    <text x="14" y="45" fill="{t["text_primary"]}" font-size="13.5" font-weight="700" class="sans">Automation Mesh</text>
    <text x="14" y="65" fill="{t["text_muted"]}" font-size="10.5" class="mono">TG · X · Meta · n8n</text>
    <text x="14" y="80" fill="{t["text_dim"]}" font-size="10" class="mono">Outbox · Human Gate</text>
  </g>

  <!-- Node 04 -->
  <g transform="translate(690, 62)">
    <rect width="186" height="92" rx="11" fill="{t["node_bg"]}" stroke="{t["emerald"]}" stroke-opacity="{t["node_stroke_op"]}" stroke-width="1.2"/>
    <rect x="0" y="0" width="186" height="4" rx="2" fill="{t["emerald"]}"/>
    <text x="14" y="24" fill="{t["emerald_soft"]}" font-size="10" font-weight="700" letter-spacing="1.2" class="mono">04 // INFRA OPS</text>
    <text x="14" y="45" fill="{t["text_primary"]}" font-size="13.5" font-weight="700" class="sans">Cloud Runtime</text>
    <text x="14" y="65" fill="{t["text_muted"]}" font-size="10.5" class="mono">FastAPI · Next.js · Go</text>
    <text x="14" y="80" fill="{t["text_dim"]}" font-size="10" class="mono">K8s · Docker · Redis</text>
  </g>

  <!-- Return Telemetry Bus -->
  <path d="M 783 154 L 783 184 L 113 184 L 113 154" stroke="url(#flow-grad-{mode})" stroke-opacity="0.38" stroke-width="1.5" stroke-dasharray="5 5" fill="none"/>
  <circle r="3" fill="{t["emerald"]}"{glow_filter}>
    <animateMotion dur="4.2s" repeatCount="indefinite" path="M 783 154 L 783 184 L 113 184 L 113 154"/>
  </circle>
  <circle r="2.6" fill="{t["cyan"]}" opacity="0"{glow_filter}>
    <animateMotion dur="4.2s" begin="2.1s" repeatCount="indefinite" path="M 783 154 L 783 184 L 113 184 L 113 154"/>
    <set attributeName="opacity" to="1" begin="2.1s"/>
  </circle>

  <rect x="168" y="170" width="564" height="28" rx="14" fill="{t["bus_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
  <text x="450" y="188" text-anchor="middle" fill="{t["text_muted"]}" font-size="10.5" letter-spacing="0.8" class="mono">OBSERVABILITY BUS · PostgreSQL · Redis · Prometheus · Grafana · Audit Trail</text>
</svg>
'''


def build_section_svg(index: str, label: str, tag: str, accent_key: str, mode: str) -> str:
    t = THEME_TOKENS[mode]
    accent = t[accent_key]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="36" viewBox="0 0 900 36" fill="none">
  <defs>
    <linearGradient id="sec-line-{index}-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.75"/>
      <stop offset="45%" stop-color="{t["sec_line_mid"]}" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="{t["sec_line_mid"]}" stop-opacity="0.08"/>
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: {FONT_MONO}; }}
  </style>
  <rect x="0" y="6" width="32" height="24" rx="6" fill="{t["pill_bg"]}" stroke="{accent}" stroke-opacity="0.65" stroke-width="1"/>
  <text x="16" y="22" text-anchor="middle" fill="{accent}" font-size="11.5" font-weight="700" class="mono">{esc(index)}</text>
  <text x="44" y="22" fill="{t["text_title"]}" font-size="13.5" font-weight="700" letter-spacing="1.6" class="mono">{esc(label)}</text>
  <line x1="340" y1="18" x2="775" y2="18" stroke="url(#sec-line-{index}-{mode})" stroke-width="1.2"/>
  <text x="892" y="22" text-anchor="end" fill="{t["text_dim"]}" font-size="10.5" letter-spacing="1" class="mono">{esc(tag)}</text>
</svg>
'''


def build_project_card_svg(project: dict[str, Any], idx: int, live_stars: int | None, mode: str) -> str:
    t = THEME_TOKENS[mode]
    accent = t[project["accent_key"]]
    delay = f"{idx * 0.9:.1f}s"
    meta_text = project["lang"]
    if live_stars is not None and live_stars > 0:
        meta_text = f"{project['lang']} · ★ {live_stars}"

    pills: list[str] = []
    x = 18
    for tag in project["tags"]:
        w = max(46, int(len(tag) * 7.2 + 16))
        if x + w > 356:
            break
        pills.append(
            f'<rect x="{x}" y="109" width="{w}" height="22" rx="6" fill="{t["pill_bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{x + w / 2:.1f}" y="123.5" text-anchor="middle" fill="{t["text_muted"]}" font-size="10" class="mono">{esc(tag)}</text>'
        )
        x += w + 7
    pills_svg = "\n  ".join(pills)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="438" height="148" viewBox="0 0 438 148" fill="none">
  <defs>
    <linearGradient id="card-bg-{idx}-{mode}" x1="0" y1="0" x2="438" y2="148" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t["card_bg_0"]}"/>
      <stop offset="100%" stop-color="{t["card_bg_1"]}"/>
    </linearGradient>
    <linearGradient id="sheen-{idx}-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{accent}" stop-opacity="{t["sheen_op"]}"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="card-clip-{idx}-{mode}">
      <rect x="1.5" y="1.5" width="435" height="145" rx="13"/>
    </clipPath>
  </defs>

  <style>
    .mono {{ font-family: {FONT_MONO}; }}
    .sans {{ font-family: {FONT_SANS}; }}
    @keyframes sweep{idx} {{
      0%, 72% {{ transform: translateX(-160px); }}
      100% {{ transform: translateX(540px); }}
    }}
    @keyframes blink{idx} {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    .sheen {{ transform: translateX(-160px); animation: sweep{idx} 6.4s {delay} ease-in-out infinite; }}
    .sdot {{ animation: blink{idx} 2.2s {delay} ease-in-out infinite; }}
  </style>

  <g clip-path="url(#card-clip-{idx}-{mode})">
    <rect x="1.5" y="1.5" width="435" height="145" rx="13" fill="url(#card-bg-{idx}-{mode})"/>
    <rect x="0" y="0" width="438" height="3.5" fill="{accent}"/>
    <polygon class="sheen" points="0,0 74,0 38,148 -36,148" fill="url(#sheen-{idx}-{mode})"/>

    <circle class="sdot" cx="22" cy="28" r="4" fill="{accent}"/>
    <text x="34" y="33" fill="{t["text_primary"]}" font-size="14.5" font-weight="700" class="mono">{esc(project["title"])}</text>

    <rect x="314" y="16" width="108" height="22" rx="11" fill="{t["pill_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
    <circle cx="326" cy="27" r="3.5" fill="{project["lang_color"]}"/>
    <text x="336" y="31" fill="{t["text_secondary"]}" font-size="10" font-weight="600" class="mono">{esc(meta_text)}</text>

    <line x1="18" y1="47" x2="420" y2="47" stroke="{t["divider"]}" stroke-width="1"/>

    <text x="18" y="70" fill="{t["text_secondary"]}" font-size="12" class="sans">{esc(project["line1"])}</text>
    <text x="18" y="90" fill="{t["text_muted"]}" font-size="12" class="sans">{esc(project["line2"])}</text>

    {pills_svg}

    <text x="420" y="124" text-anchor="end" fill="{accent}" font-size="10.5" font-weight="700" letter-spacing="0.6" class="mono">OPEN ↗</text>
  </g>

  <rect x="1.5" y="1.5" width="435" height="145" rx="13" stroke="{t["border"]}" stroke-width="1.2"/>
</svg>
'''


def build_blog_card_svg(post: dict[str, str], idx: int, mode: str) -> str:
    t = THEME_TOKENS[mode]
    accent_keys = ["cyan", "violet", "emerald", "amber"]
    accent = t[accent_keys[idx % len(accent_keys)]]
    title = truncate_visual(post["title"], 52.0)
    desc = truncate_visual(post["desc"] or "Read full engineering article on jqbg.030802.xyz", 66.0)
    tx_code = f"TX_{idx + 1:02d}"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="84" viewBox="0 0 900 84" fill="none">
  <defs>
    <linearGradient id="blog-bg-{idx}-{mode}" x1="0" y1="0" x2="900" y2="84" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t["blog_bg_0"]}"/>
      <stop offset="100%" stop-color="{t["blog_bg_1"]}"/>
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: {FONT_MONO}; }}
    .sans {{ font-family: {FONT_SANS}; }}
    @keyframes bpulse{idx} {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
    .bdot {{ animation: bpulse{idx} 2.4s {idx * 0.5:.1f}s ease-in-out infinite; }}
  </style>

  <rect x="1.5" y="1.5" width="897" height="81" rx="12" fill="url(#blog-bg-{idx}-{mode})" stroke="{t["border"]}" stroke-width="1.2"/>
  <rect x="1.5" y="14" width="3.5" height="56" rx="1.8" fill="{accent}"/>

  <rect x="18" y="16" width="112" height="52" rx="9" fill="{t["pill_bg"]}" stroke="{t["border"]}" stroke-width="1"/>
  <circle class="bdot" cx="31" cy="31" r="3.2" fill="{accent}"/>
  <text x="41" y="35" fill="{accent}" font-size="11" font-weight="700" letter-spacing="1" class="mono">{tx_code}</text>
  <text x="28" y="56" fill="{t["text_muted"]}" font-size="11" class="mono">{esc(post["date"])}</text>

  <text x="148" y="36" fill="{t["text_primary"]}" font-size="15" font-weight="700" class="sans">{esc(title)}</text>
  <text x="148" y="60" fill="{t["text_muted"]}" font-size="12" class="sans">{esc(desc)}</text>

  <rect x="794" y="27" width="86" height="30" rx="8" fill="{t["pill_bg"]}" stroke="{accent}" stroke-opacity="0.55" stroke-width="1"/>
  <text x="837" y="46" text-anchor="middle" fill="{accent}" font-size="11" font-weight="700" letter-spacing="0.8" class="mono">READ ↗</text>
</svg>
'''


def build_footer_svg(mode: str) -> str:
    t = THEME_TOKENS[mode]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="62" viewBox="0 0 900 62" fill="none">
  <defs>
    <linearGradient id="f-bg-{mode}" x1="0" y1="0" x2="900" y2="62" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t["footer_bg_0"]}"/>
      <stop offset="50%" stop-color="{t["footer_bg_1"]}"/>
      <stop offset="100%" stop-color="{t["footer_bg_0"]}"/>
    </linearGradient>
    <linearGradient id="laser-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t["cyan"]}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t["cyan"]}" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="{t["violet"]}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="f-clip-{mode}">
      <rect x="1.5" y="1.5" width="897" height="59" rx="12"/>
    </clipPath>
  </defs>
  <style>
    .mono {{ font-family: {FONT_MONO}; }}
    @keyframes slideLaser {{
      0% {{ transform: translateX(-220px); }}
      100% {{ transform: translateX(960px); }}
    }}
    .lbar {{ animation: slideLaser 4.8s linear infinite; }}
  </style>

  <g clip-path="url(#f-clip-{mode})">
    <rect x="1.5" y="1.5" width="897" height="59" rx="12" fill="url(#f-bg-{mode})"/>
    <rect class="lbar" x="0" y="0" width="200" height="2.5" fill="url(#laser-{mode})"/>
    <text x="450" y="28" text-anchor="middle" fill="{t["text_secondary"]}" font-size="11.5" font-weight="600" letter-spacing="1.6" class="mono">END_OF_TRANSMISSION // JUNQING · SHANGHAI</text>
    <text x="450" y="47" text-anchor="middle" fill="{t["text_dim"]}" font-size="10.5" letter-spacing="0.8" class="mono">Stay in a good mood to keep the stress away every day. · Auto-synced via GitHub Actions</text>
  </g>
  <rect x="1.5" y="1.5" width="897" height="59" rx="12" stroke="{t["border"]}" stroke-width="1.2"/>
</svg>
'''


def update_readme_blog_block(posts: list[dict[str, str]]) -> None:
    if not README_PATH.exists() or not posts:
        return
    content = README_PATH.read_text(encoding="utf-8")
    start_marker = "<!-- BLOG-FEED:START -->"
    end_marker = "<!-- BLOG-FEED:END -->"
    if start_marker not in content or end_marker not in content:
        return

    lines = [start_marker, '<div align="center">']
    for idx, post in enumerate(posts):
        safe_title = esc(post["title"])
        safe_url = esc(post["link"])
        n = idx + 1
        lines.append(
            f'  <a href="{safe_url}"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="./assets/blog/dark/post-{n}.svg" />'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/blog/light/post-{n}.svg" />'
            f'<img width="100%" src="./assets/blog/light/post-{n}.svg" alt="{safe_title}" />'
            f'</picture></a>'
        )
    lines.append("</div>")
    lines.append(end_marker)
    replacement = "\n".join(lines)

    pattern = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), re.DOTALL)
    updated = pattern.sub(replacement, content, count=1)
    README_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    telemetry = fetch_github_telemetry()
    print(f"[info] Telemetry: {telemetry['contributions']} contribs, {telemetry['public_repos']} repos, {telemetry['stars']} stars")

    sections = [
        ("section-arch.svg", "01", "SYSTEM_ARCHITECTURE", "AI AGENTS & INFRA", "cyan"),
        ("section-projects.svg", "02", "ACTIVE_DEPLOYMENTS", "CLICK CARD TO OPEN", "violet"),
        ("section-stack.svg", "03", "TECH_MATRIX", "18 CORE MODULES", "sky"),
        ("section-analytics.svg", "04", "TELEMETRY_ANALYTICS", "RGB-SOFT LIVE", "rose"),
        ("section-blog.svg", "05", "TRANSMISSION_FEED", "JQBG.030802.XYZ RSS", "emerald"),
        ("section-pacman.svg", "06", "ARCADE_CONTRIBUTION", "PAC-MAN ENGINE", "amber"),
    ]

    posts = fetch_blog_posts(limit=4)
    print(f"[info] Fetched {len(posts)} blog posts from {RSS_URL}")
    repo_stars = telemetry.get("repo_stars", {})

    for mode in ("dark", "light"):
        hud_dir = ASSETS / "hud" / mode
        proj_dir = ASSETS / "projects" / mode
        blog_dir = ASSETS / "blog" / mode
        hud_dir.mkdir(parents=True, exist_ok=True)
        proj_dir.mkdir(parents=True, exist_ok=True)
        blog_dir.mkdir(parents=True, exist_ok=True)

        (hud_dir / "hero.svg").write_text(build_hero_svg(telemetry, mode), encoding="utf-8")
        (hud_dir / "pipeline.svg").write_text(build_pipeline_svg(mode), encoding="utf-8")
        (hud_dir / "footer.svg").write_text(build_footer_svg(mode), encoding="utf-8")

        for filename, idx, label, tag, accent_key in sections:
            (hud_dir / filename).write_text(build_section_svg(idx, label, tag, accent_key, mode), encoding="utf-8")

        for idx, project in enumerate(PROJECTS):
            repo_name = project["repo"]
            stars = repo_stars.get(repo_name) if repo_name else None
            (proj_dir / f"{project['id']}.svg").write_text(
                build_project_card_svg(project, idx, stars, mode), encoding="utf-8"
            )

        if posts:
            for old in blog_dir.glob("post-*.svg"):
                old.unlink()
            for idx, post in enumerate(posts):
                (blog_dir / f"post-{idx + 1}.svg").write_text(
                    build_blog_card_svg(post, idx, mode), encoding="utf-8"
                )

    if posts:
        update_readme_blog_block(posts)

    print("[ok] Dual-theme (dark + light) Cyber HUD SVG build complete.")


if __name__ == "__main__":
    main()
