#!/bin/bash
# Render the launchers at Sunshine's 3:4 poster ratio.
set -eu
poster() {
  rsvg-convert -o "/usr/share/sunshine/$1.png" <<SVG
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 300 400">
  <defs>
    <linearGradient id="sky" x2="0.35" y2="1">
      <stop stop-color="$3"/><stop offset="1" stop-color="$4"/>
    </linearGradient>
  </defs>
  <rect width="300" height="400" fill="url(#sky)"/>
  <circle cx="150" cy="158" r="118" fill="white" opacity=".12"/>
  <circle cx="150" cy="158" r="100" fill="white" opacity=".12"/>
  <g stroke="white" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round">
    $5
  </g>
  <path d="M0 279 Q95 225 210 267 T370 237 V400 H0Z" fill="#12172d" opacity=".10"/>
  <path d="M0 260 Q140 335 300 241 V400 H0Z" fill="#12172d" opacity=".18"/>
  <text x="150" y="338" text-anchor="middle" font-family="DejaVu Sans" font-size="31" font-weight="bold" fill="white">$2</text>
</svg>
SVG
}
poster workspace Desktop '#488fe8' '#263492' '
  <rect x="84" y="108" width="132" height="87" rx="8"/>
  <path d="M150 196V216 M124 216H176 M85 176H215"/>
  <path d="M118 144l15 14 29-29" opacity=".85"/>'
poster transport OpenTTD '#ff9843' '#bc321b' '
  <rect x="99" y="101" width="102" height="99" rx="18"/>
  <path d="M100 121H200 M100 160H200 M150 121V160 M121 200l-19 25 M179 200l19 25 M115 214H185"/>
  <circle cx="123" cy="180" r="3"/><circle cx="177" cy="180" r="3"/>
  <path d="M137 88h26"/>'
poster network Net '#21bba7' '#005265' '
  <path d="M100 119v39h90 M150 118v77 M100 199V158 M200 197V158"/>
  <g fill="#007668">
    <rect x="87" y="94" width="26" height="26" rx="5"/>
    <rect x="137" y="94" width="26" height="26" rx="5"/>
    <rect x="87" y="196" width="26" height="26" rx="5"/>
    <rect x="137" y="196" width="26" height="26" rx="5"/>
    <rect x="187" y="145" width="26" height="26" rx="5"/>
    <rect x="187" y="196" width="26" height="26" rx="5"/>
  </g>'
poster folders Files '#ad84f4' '#5e29a4' '
  <path d="M88 188v-69q0-9 9-9h37l16 16h52q9 0 9 10v12"/>
  <path d="M88 198l17-49h119l-19 55H92Z"/>'
poster shell Terminal '#50647b' '#15182d' '
  <rect x="82" y="105" width="136" height="106" rx="11"/>
  <path d="M84 129h132 M110 150l20 18-20 19 M152 187h37"/>'
