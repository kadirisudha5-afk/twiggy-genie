"""Generate crisp, category-matched food and restaurant SVG illustrations."""

from __future__ import annotations

import pathlib

FOOD_SVGS: dict[str, tuple[str, str, str, str, str]] = {
    "biryani": (
        "#FFF7ED",
        "#EA580C",
        "#9A3412",
        "Biryani & Handi",
        '<ellipse cx="160" cy="122" rx="74" ry="28" fill="#FDBA74"/>'
        '<path d="M94 122c0 34 29 52 66 52s66-18 66-52H94z" fill="#EA580C"/>'
        '<ellipse cx="160" cy="116" rx="60" ry="18" fill="#FEF3C7"/>'
        '<circle cx="142" cy="114" r="5" fill="#B45309"/>'
        '<circle cx="174" cy="118" r="6" fill="#DC2626"/>'
        '<circle cx="158" cy="110" r="4" fill="#15803D"/>'
        '<path d="M134 74c-4-10 4-16 0-24M160 70c-4-10 4-16 0-24M186 74c-4-10 4-16 0-24" stroke="#EA580C" stroke-width="4" stroke-linecap="round" fill="none"/>',
    ),
    "dosa": (
        "#FEFCE8",
        "#CA8A04",
        "#713F12",
        "South Indian Tiffin",
        '<path d="M64 148L162 66l88 82H64z" fill="#FACC15" stroke="#CA8A04" stroke-width="4" stroke-linejoin="round"/>'
        '<circle cx="92" cy="166" r="16" fill="#FDE68A" stroke="#D97706" stroke-width="3"/>'
        '<circle cx="136" cy="166" r="16" fill="#FDE68A" stroke="#16A34A" stroke-width="3"/>'
        '<circle cx="180" cy="166" r="16" fill="#FDE68A" stroke="#DC2626" stroke-width="3"/>',
    ),
    "pizza": (
        "#FEF2F2",
        "#DC2626",
        "#7F1D1D",
        "Woodfired Pizza",
        '<circle cx="160" cy="118" r="66" fill="#FDBA74" stroke="#EA580C" stroke-width="6"/>'
        '<circle cx="160" cy="118" r="54" fill="#FEF08A"/>'
        '<circle cx="142" cy="100" r="9" fill="#DC2626"/>'
        '<circle cx="180" cy="108" r="9" fill="#DC2626"/>'
        '<circle cx="154" cy="138" r="9" fill="#DC2626"/>'
        '<circle cx="178" cy="136" r="5" fill="#16A34A"/>'
        '<circle cx="130" cy="126" r="5" fill="#16A34A"/>',
    ),
    "burger": (
        "#FFFBEB",
        "#D97706",
        "#78350F",
        "Gourmet Burger",
        '<path d="M98 106c0-26 28-44 62-44s62 18 62 44H98z" fill="#F59E0B"/>'
        '<rect x="92" y="110" width="136" height="12" rx="6" fill="#22C55E"/>'
        '<rect x="94" y="124" width="132" height="16" rx="6" fill="#78350F"/>'
        '<rect x="96" y="142" width="128" height="18" rx="8" fill="#D97706"/>'
        '<circle cx="135" cy="82" r="3" fill="#FEF3C7"/>'
        '<circle cx="160" cy="76" r="3" fill="#FEF3C7"/>'
        '<circle cx="184" cy="84" r="3" fill="#FEF3C7"/>',
    ),
    "noodles": (
        "#FEF2F2",
        "#E11D48",
        "#881337",
        "Asian Wok & Noodles",
        '<path d="M92 120h136c-6 36-32 54-68 54s-62-18-68-54z" fill="#E11D48"/>'
        '<path d="M106 116c18-16 36-16 54 0s36 16 54 0" stroke="#FDE047" stroke-width="6" fill="none" stroke-linecap="round"/>'
        '<path d="M112 104c18-14 32-14 48 0s30 14 48 0" stroke="#FACC15" stroke-width="6" fill="none" stroke-linecap="round"/>'
        '<line x1="185" y1="56" x2="130" y2="114" stroke="#78350F" stroke-width="5" stroke-linecap="round"/>'
        '<line x1="206" y1="60" x2="144" y2="114" stroke="#92400E" stroke-width="5" stroke-linecap="round"/>',
    ),
    "curry": (
        "#FFF7ED",
        "#C2410C",
        "#7C2D12",
        "Rich Indian Curry",
        '<ellipse cx="160" cy="128" rx="68" ry="42" fill="#9A3412"/>'
        '<ellipse cx="160" cy="120" rx="58" ry="32" fill="#EA580C"/>'
        '<circle cx="144" cy="116" r="10" fill="#FEF3C7"/>'
        '<circle cx="172" cy="124" r="10" fill="#FEF3C7"/>'
        '<path d="M152 104c6-6 14-6 20 0" stroke="#16A34A" stroke-width="4" fill="none" stroke-linecap="round"/>',
    ),
    "tandoori": (
        "#FFF1F2",
        "#BE123C",
        "#881337",
        "Tandoor & Kebabs",
        '<rect x="84" y="106" width="152" height="10" rx="5" fill="#78716C"/>'
        '<rect x="108" y="92" width="24" height="38" rx="8" fill="#DC2626"/>'
        '<rect x="148" y="92" width="24" height="38" rx="8" fill="#EA580C"/>'
        '<rect x="188" y="92" width="24" height="38" rx="8" fill="#DC2626"/>'
        '<circle cx="140" cy="111" r="6" fill="#22C55E"/>'
        '<circle cx="180" cy="111" r="6" fill="#FACC15"/>',
    ),
    "seafood": (
        "#ECFEFF",
        "#0891B2",
        "#164E63",
        "Coastal & Seafood",
        '<path d="M86 124c24-32 76-36 112-8l28-20v56l-28-20c-36 28-88 24-112-8z" fill="#06B6D4"/>'
        '<circle cx="112" cy="120" r="5" fill="#FFFFFF"/>'
        '<path d="M74 162c22-8 44 8 66 0s44 8 66 0s44 8 44 0" stroke="#0891B2" stroke-width="4" fill="none" stroke-linecap="round"/>',
    ),
    "chaat": (
        "#FFFBEB",
        "#EA580C",
        "#78350F",
        "Street Food & Chaat",
        '<circle cx="124" cy="120" r="24" fill="#F59E0B"/>'
        '<circle cx="164" cy="112" r="26" fill="#FBBF24"/>'
        '<circle cx="196" cy="124" r="22" fill="#F59E0B"/>'
        '<circle cx="164" cy="106" r="10" fill="#16A34A"/>'
        '<circle cx="126" cy="116" r="8" fill="#DC2626"/>',
    ),
    "healthy": (
        "#ECFDF5",
        "#059669",
        "#064E3B",
        "Fresh Healthy Bowl",
        '<path d="M88 118h144c-6 36-34 56-72 56s-66-20-72-56z" fill="#10B981"/>'
        '<circle cx="130" cy="104" r="20" fill="#4ADE80"/>'
        '<circle cx="170" cy="98" r="22" fill="#22C55E"/>'
        '<circle cx="196" cy="108" r="16" fill="#F97316"/>'
        '<circle cx="150" cy="112" r="8" fill="#EF4444"/>',
    ),
    "dessert": (
        "#FDF2F8",
        "#DB2777",
        "#831843",
        "Cakes & Mithai",
        '<path d="M100 156h120v-40c0-10-12-18-60-18s-60 8-60 18v40z" fill="#F472B6"/>'
        '<rect x="96" y="154" width="128" height="14" rx="7" fill="#BE185D"/>'
        '<circle cx="160" cy="82" r="12" fill="#DC2626"/>'
        '<path d="M160 70c4-8 12-12 18-10" stroke="#16A34A" stroke-width="4" fill="none" stroke-linecap="round"/>',
    ),
    "beverage": (
        "#F5F3FF",
        "#7C3AED",
        "#4C1D95",
        "Drinks & Shakes",
        '<path d="M126 84h68l-10 88h-48l-10-88z" fill="#C4B5FD" stroke="#7C3AED" stroke-width="4"/>'
        '<line x1="172" y1="56" x2="156" y2="130" stroke="#EA580C" stroke-width="5" stroke-linecap="round"/>'
        '<ellipse cx="160" cy="86" rx="32" ry="8" fill="#FFFFFF"/>',
    ),
}


def main() -> None:
    base = pathlib.Path("frontend/public/images")
    (base / "food").mkdir(parents=True, exist_ok=True)
    (base / "restaurants").mkdir(parents=True, exist_ok=True)

    for key, (bg, accent, dark, label, shape) in FOOD_SVGS.items():
        food_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220" fill="none">\n'
            f'  <rect width="320" height="220" rx="18" fill="{bg}"/>\n'
            f'  <circle cx="275" cy="36" r="48" fill="{accent}" fill-opacity="0.08"/>\n'
            f'  <circle cx="42" cy="192" r="56" fill="{accent}" fill-opacity="0.08"/>\n'
            f'  {shape}\n'
            f'  <text x="160" y="198" text-anchor="middle" font-family="Inter, system-ui, sans-serif" '
            f'font-size="13" font-weight="700" fill="{dark}">{label}</text>\n'
            f"</svg>\n"
        )
        (base / "food" / f"{key}.svg").write_text(food_svg, encoding="utf-8")

        rest_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 240" fill="none">\n'
            f'  <rect width="480" height="240" fill="{bg}"/>\n'
            f'  <circle cx="420" cy="40" r="90" fill="{accent}" fill-opacity="0.12"/>\n'
            f'  <g transform="translate(80, 10)">{shape}</g>\n'
            f'  <rect x="24" y="194" width="172" height="28" rx="14" fill="{accent}"/>\n'
            f'  <text x="110" y="212" text-anchor="middle" font-family="Inter, system-ui, sans-serif" '
            f'font-size="12" font-weight="700" fill="#FFFFFF">{label}</text>\n'
            f"</svg>\n"
        )
        (base / "restaurants" / f"{key}.svg").write_text(rest_svg, encoding="utf-8")

    print(f"Generated {len(FOOD_SVGS)} food SVGs and {len(FOOD_SVGS)} restaurant SVGs.")


if __name__ == "__main__":
    main()
