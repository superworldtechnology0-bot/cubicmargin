import Link from "next/link";
export function Logo() {
  return (
    <Link
      href="/"
      className="flex items-center gap-2 text-[23px] font-bold tracking-[-.055em] leading-none"
    >
      <img src="/icon.svg" alt="" width={30} height={33} />
      CubicMargin
    </Link>
  );
}
