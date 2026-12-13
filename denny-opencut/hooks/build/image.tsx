import type { ComponentProps } from "react"

type ImageProps = ComponentProps<"img"> & {
  fill?: boolean
  unoptimized?: boolean
  priority?: boolean
}

export default function Image({ fill, unoptimized, priority, style, ...props }: ImageProps) {
  const box = fill ? { position: "absolute", inset: 0, width: "100%", height: "100%" } as const : {}
  return <img {...props} style={{ ...box, ...style }} />
}
