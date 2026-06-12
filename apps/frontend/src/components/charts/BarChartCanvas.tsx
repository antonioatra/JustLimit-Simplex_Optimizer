import { useEffect, useRef } from 'react'
import p5 from 'p5'
import { brl, int, pct, compact } from '../../services/format'
import type { DistributionBucket } from '../../services/types'

type BarChartCanvasProps = {
  buckets: DistributionBucket[]
  height?: number
}

const niceMax = (v: number) => {
  if (v <= 0) return 1
  const mag = Math.pow(10, Math.floor(Math.log10(v)))
  const norm = v / mag
  const step = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10
  return step * mag
}

/**
 * Gráfico de barras em p5.js. As barras crescem com easing escalonado na entrada
 * e a barra sob o cursor ganha destaque com tooltip (clientes, limite médio, receita).
 */
export function BarChartCanvas({ buckets, height = 300 }: BarChartCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const sketch = (p: p5) => {
      const pad = { left: 58, right: 20, top: 24, bottom: 46 }
      const barTop = p.color('#00aeef')
      const barBottom = p.color('#0284c7')

      let data: DistributionBucket[] = []
      let yMax = 1
      let entryStart = 0
      let hovered: number | null = null

      const recompute = () => {
        data = buckets
        yMax = niceMax(Math.max(1, ...data.map((d) => d.count)))
        entryStart = p.millis()
        hovered = null
      }

      const plotW = () => p.width - pad.left - pad.right
      const plotH = () => height - pad.top - pad.bottom
      const ease = (t: number) => 1 - Math.pow(1 - p.constrain(t, 0, 1), 3)
      const bandX = (i: number) => pad.left + (plotW() * i) / data.length
      const bandW = () => (plotW() / Math.max(data.length, 1)) * 0.6
      const bandPad = () => (plotW() / Math.max(data.length, 1)) * 0.2

      p.setup = () => {
        const w = Math.max(container.clientWidth, 240)
        const canvas = p.createCanvas(w, height)
        canvas.parent(container)
        recompute()
      }

      const drawAxes = () => {
        p.textSize(11)
        for (let t = 0; t <= 4; t++) {
          const gy = pad.top + (plotH() * t) / 4
          p.stroke('#eef2f7')
          p.strokeWeight(1)
          p.line(pad.left, gy, p.width - pad.right, gy)
          p.noStroke()
          p.fill('#64748b')
          p.textAlign(p.RIGHT, p.CENTER)
          p.text(compact(Math.round(p.lerp(yMax, 0, t / 4))), pad.left - 10, gy)
        }
      }

      const drawLabel = (label: string, cx: number, y: number, maxW: number) => {
        let size = 11
        p.textStyle(p.NORMAL)
        while (size > 8) {
          p.textSize(size)
          if (p.textWidth(label) <= maxW) break
          size -= 1
        }
        p.textSize(size)
        let text = label
        if (p.textWidth(text) > maxW) {
          while (text.length > 1 && p.textWidth(text + '…') > maxW) text = text.slice(0, -1)
          text += '…'
        }
        p.fill('#475569')
        p.textAlign(p.CENTER, p.TOP)
        p.text(text, cx, y)
      }

      const detectHover = () => {
        hovered = null
        for (let i = 0; i < data.length; i++) {
          const x = bandX(i) + bandPad()
          const w = bandW()
          if (p.mouseX >= x && p.mouseX <= x + w && p.mouseY >= pad.top && p.mouseY <= height - pad.bottom) {
            hovered = i
          }
        }
      }

      const drawTooltip = (i: number) => {
        const d = data[i]
        const lines = [d.label, `Clientes: ${int(d.count)}`, `Limite médio: ${brl(d.limite_medio)}`, `Receita: ${brl(d.receita)}`]
        if (d.aprovados !== undefined) {
          lines.splice(2, 0, `% aprovado pelo modelo: ${pct((d.aprovados / Math.max(d.count, 1)) * 100)}`)
        }
        p.textSize(12)
        p.textStyle(p.NORMAL)
        const w = Math.max(...lines.map((l) => p.textWidth(l))) + 22
        const h = lines.length * 18 + 14
        let tx = bandX(i) + bandPad() + bandW() / 2 - w / 2
        tx = p.constrain(tx, 4, p.width - w - 4)
        const ty = Math.max(4, pad.top - 4)
        p.noStroke()
        p.fill(19, 32, 51, 245)
        p.rect(tx, ty, w, h, 8)
        p.textAlign(p.LEFT, p.TOP)
        lines.forEach((l, k) => {
          p.fill(k === 0 ? p.color('#7dd3fc') : p.color(255))
          p.textStyle(k === 0 ? p.BOLD : p.NORMAL)
          p.text(l, tx + 11, ty + 9 + k * 18)
        })
        p.textStyle(p.NORMAL)
      }

      p.draw = () => {
        p.background('#fbfdff')
        if (data.length === 0) return
        drawAxes()
        detectHover()

        const elapsed = p.millis() - entryStart
        const baseY = height - pad.bottom

        for (let i = 0; i < data.length; i++) {
          const prog = ease((elapsed - i * 110) / 560)
          if (prog <= 0) continue
          const x = bandX(i) + bandPad()
          const w = bandW()
          const full = (data[i].count / yMax) * plotH()
          const h = full * prog
          const isHover = i === hovered

          for (let s = 0; s <= h; s++) {
            p.stroke(p.lerpColor(barBottom, barTop, s / Math.max(h, 1)))
            p.line(x, baseY - s, x + w, baseY - s)
          }
          if (isHover) {
            p.noFill()
            p.stroke('#0369a1')
            p.strokeWeight(2)
            p.rect(x, baseY - h, w, h, 4, 4, 0, 0)
          }

          if (prog > 0.9) {
            p.noStroke()
            p.textSize(11)
            p.textStyle(p.BOLD)
            const topY = baseY - h
            if (topY - 6 > pad.top) {
              p.fill('#334155')
              p.textAlign(p.CENTER, p.BOTTOM)
              p.text(compact(data[i].count), x + w / 2, topY - 5)
            } else {
              p.fill(255)
              p.textAlign(p.CENTER, p.TOP)
              p.text(compact(data[i].count), x + w / 2, topY + 6)
            }
            p.textStyle(p.NORMAL)
          }

          p.noStroke()
          drawLabel(data[i].label, x + w / 2, baseY + 9, plotW() / data.length - 6)
        }

        if (hovered !== null) drawTooltip(hovered)
      }
    }

    const instance = new p5(sketch)
    const observer = new ResizeObserver(() => {
      const w = Math.max(container.clientWidth, 240)
      if (w > 0) instance.resizeCanvas(w, height)
    })
    observer.observe(container)

    return () => {
      observer.disconnect()
      instance.remove()
    }
  }, [buckets, height])

  return (
    <div
      ref={containerRef}
      className="w-full"
      style={{ height }}
      role="img"
      aria-label="Gráfico de barras da distribuição de clientes"
    />
  )
}
