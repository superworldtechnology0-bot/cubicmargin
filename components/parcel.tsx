import Image from "next/image";
import carton from "@/public/carton.webp";

export function Parcel() {
  return (
    <figure className="art" aria-label="A 16 by 12 by 10 inch parcel">
      <Image
        src={carton}
        alt="Cardboard parcel sealed with blue tape"
        priority
        unoptimized
        className="w-full"
      />
      <svg
        viewBox="0 0 624 540"
        className="absolute inset-0 w-full"
        aria-hidden
      >
        <g fill="none" stroke="#3865f3" strokeWidth="1.35">
          <path
            d="M57 389v33 M380 503v33 M566 392v35 M575 158h44 M576 385h43"
            strokeDasharray="4 4"
          />
          <path d="M57 414l126 44.4m69 24.4L380 528 445 489m56-33 65-38 M608 158v80m0 67v80" />
          <path
            fill="#3865f3"
            d="m57 414 9 -1 -2 6Z M380 528l-10 -1 2 -6Z M380 528l6 -8 3 5Z M566 418l-6 8 -3 -5Z M608 158l-3 9h6Z M608 385l-3 -9h6Z"
          />
        </g>
        {[
          [218, 471, 19.4, 16],
          [474, 472, -31, 12],
          [608, 271, -90, 10],
        ].map(([x, y, r, n]) => (
          <text
            key={n}
            transform={`translate(${x} ${y}) rotate(${r})`}
            y="6"
            fill="#204ad6"
            fontSize="18"
            fontWeight="620"
            textAnchor="middle"
          >
            {n} in
          </text>
        ))}
      </svg>
    </figure>
  );
}
