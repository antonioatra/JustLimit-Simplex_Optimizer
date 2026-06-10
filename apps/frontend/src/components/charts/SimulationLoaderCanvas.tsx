import { useEffect, useRef } from 'react'
import p5 from 'p5'

type SimulationLoaderCanvasProps = {
  size?: number
}

/**
 * Loader da otimização em p5.js: um arco suave gira sobre um trilho leve, com a
 * cauda esmaecendo. Minimalista, na paleta PAN.
 */
export function SimulationLoaderCanvas({ size = 96 }: SimulationLoaderCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const sketch = (p: p5) => {
      const arc = p.color('#06b2fc')
      const segs = 56
      const span = p.PI * 1.5

      p.setup = () => {
        const canvas = p.createCanvas(size, size)
        canvas.parent(container)
      }

      p.draw = () => {
        p.clear()
        const cx = p.width / 2
        const cy = p.height / 2
        const r = size * 0.3
        const weight = size * 0.055

        p.noFill()
        p.strokeCap(p.ROUND)
        p.strokeWeight(weight)
        p.stroke('#e9eff6')
        p.circle(cx, cy, r * 2)

        const lead = p.frameCount * 0.055
        p.strokeWeight(weight)
        for (let i = 0; i < segs; i++) {
          const t = i / (segs - 1)
          const a = lead - t * span
          const c = p.color(arc)
          c.setAlpha((1 - t) * 255)
          p.stroke(c)
          p.point(cx + Math.cos(a) * r, cy + Math.sin(a) * r)
        }
      }
    }

    const instance = new p5(sketch)
    return () => instance.remove()
  }, [size])

  return (
    <div
      ref={containerRef}
      style={{ width: size, height: size }}
      role="status"
      aria-label="Rodando otimização"
    />
  )
}
