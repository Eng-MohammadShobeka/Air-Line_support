import Image from "next/image";

export default function BrandMark({ className }: { className: string }) {
  return <Image
    src="/airline-support-mark.svg"
    alt=""
    width={52}
    height={52}
    className={className}
    priority
  />;
}
