import React from "react";

export default function Parcel({ values }) {
  const [l, w, h] = values;
  return (
    <svg viewBox="0 0 560 490" aria-hidden="true">
      <defs>
        <linearGradient id="front" x2=".8" y2="1">
          <stop stopColor="#e8b678" />
          <stop offset="1" stopColor="#c78a4d" />
        </linearGradient>
        <linearGradient id="side" x2=".85" y2="1">
          <stop stopColor="#ac6b34" />
          <stop offset="1" stopColor="#915324" />
        </linearGradient>
        <filter id="grain">
          <feTurbulence
            baseFrequency=".62"
            numOctaves="3"
            stitchTiles="stitch"
          />
        </filter>
        <filter id="blur" x="-40%" y="-100%" width="180%" height="300%">
          <feGaussianBlur stdDeviation="15" />
        </filter>
        <pattern id="bars" width="13" height="24" patternUnits="userSpaceOnUse">
          <path d="M0 0v24m3 0V0m6 0v24" stroke="#222" strokeWidth="2" />
          <path d="M6 0v24" stroke="black" />
        </pattern>
      </defs>
      <path
        d="M67 322L291 438 526 294 300 240Z"
        filter="url(#blur)"
        opacity=".24"
      />
      <g strokeLinejoin="round">
        <path fill="#f5cd95" d="M80 145L265 53 485 150 300 250Z" />
        <path fill="url(#front)" d="M80 145L300 250V427L80 315Z" />
        <path fill="url(#side)" d="M300 250L485 150V320L300 427Z" />
        <path d="M173 99L393 200L345 226L125 123Z" fill="#214df3" />
        <path d="M173 99L393 200L440 174L220 75Z" fill="#426bff" />
        <path d="M345 226L440 174V237L345 289Z" fill="#1236ba" />
        <path
          d="M173 99L393 200V261"
          fill="none"
          stroke="#332310"
          opacity=".55"
          strokeWidth="2"
        />
        <path
          d="M80 145L300 250 485 150"
          fill="none"
          stroke="white"
          opacity=".45"
          strokeWidth="2"
        />
        <path
          d="M80 145L265 53 485 150V320L300 427 80 315Z"
          filter="url(#grain)"
          opacity=".28"
          style={{
            mixBlendMode: "multiply",
            clipPath:
              "polygon(0% 24.6%,45.7% 0%,100% 26%,100% 71.4%,54.3% 100%,0% 70%)",
            transformBox: "fill-box",
          }}
        />
        <g transform="matrix(1 .5 0 1 103 184)">
          <rect width="112" height="97" fill="#fffcf4" rx="2" />
          <text x="8" y="18" fontSize="12" fontWeight="800">
            CM / 01
          </text>
          <rect x="8" y="26" width="96" height="2" />
          <path stroke="#555" strokeWidth="3" d="M8 36h54M8 43h42M8 50h48" />
          <rect x="77" y="33" width="25" height="20" />
          <rect x="8" y="62" width="94" height="24" fill="url(#bars)" />
        </g>
        <g transform="matrix(1 .5 0 1 242 347)" fill="#442e17">
          <path d="M0 28h38v3H0zM4 10L11 0l7 10h-5v15H9V10zm17 0 7-10 7 10h-5v15h-4V10z" />
        </g>
        <g
          transform="matrix(1 -.57 0 1 412 310)"
          fill="none"
          stroke="#432813"
          strokeWidth="3"
        >
          <rect width="47" height="39" rx="3" />
          <path d="M8 20q15-25 31 0H8m16 0v10q-4 6-7 0" />
        </g>
      </g>
      <g stroke="#2455ef" strokeWidth="1.4" fill="none">
        <path d="M68 343l220 113M57 350l22-14m198 127 22-14M315 456l185-107M304 449l22 14m163-121 22 14M518 150v170m-10-170h20m-20 170h20" />
      </g>
      {[
        [178, 399, 27, l],
        [408, 402, -30, w],
        [518, 235, -90, h],
      ].map(([x, y, a, n]) => (
        <g key={x} transform={`translate(${x} ${y}) rotate(${a})`}>
          <rect x="-36" y="-15" width="72" height="30" rx="5" fill="#f7f9ff" />
          <text
            textAnchor="middle"
            y="5"
            fontSize="16"
            fontWeight="600"
            fill="#204adc"
          >
            {n} in
          </text>
        </g>
      ))}
    </svg>
  );
}
