import { useEffect, useRef } from 'react'
import p5 from 'p5'
import { compact, int } from '../../services/format'
import type { RiskReturnPoint } from '../../services/types'

type RiskReturnCanvasProps = {
  points: RiskReturnPoint[]
  height?: number
}

const fmtNum = (v: number) => v.toLocaleString('pt-BR', { maximumFractionDigits: 2 })
const fmtPct = (v: number) => `${(v * 100).toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`

/**
 * Curva Risco × Retorno desenhada em p5.js. Os pontos entram com easing,
 * a curva conectora é traçada progressivamente e o ponto sob o cursor pulsa.
 * Hover revela o tooltip; clique fixa o ponto destacado.
 */
export function RiskReturnCanvas({ points, height = 340 }: RiskReturnCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const sketch = (p: p5) => {
      const pad = { left: 74, right: 24, top: 28, bottom: 48 }
      const lowRisk = p.color('#00aeef')
      const highRisk = p.color('#ff4757')

      let data: RiskReturnPoint[] = []
      let xMin = 0
      let xMax = 1
      let yMin = 0
      let yMax = 1
      let entryStart = 0
      let hovered: number | null = null
      let pinned: number | null = null

      const recompute = () => {
        data = [...points].sort((a, b) => a.pd_medio - b.pd_medio)
        if (data.length === 0) return
        const xs = data.map((d) => d.pd_medio)
        const ys = data.map((d) => d.rentabilidade)
        xMin = Math.min(...xs)
        xMax = Math.max(...xs)
        yMin = Math.min(...ys)
        yMax = Math.max(...ys)
        const xSpan = xMax - xMin || 1
        const ySpan = yMax - yMin || 1
        xMin -= xSpan * 0.08
        xMax += xSpan * 0.08
        yMin -= ySpan * 0.12
        yMax += ySpan * 0.12
        entryStart = p.millis()
        hovered = null
        pinned = null
      }

      const plotX = (v: number) => p.map(v, xMin, xMax, pad.left, p.width - pad.right)
      const plotY = (v: number) => p.map(v, yMin, yMax, height - pad.bottom, pad.top)
      const colorFor = (i: number) => p.lerpColor(lowRisk, highRisk, data.length > 1 ? i / (data.length - 1) : 0)
      const ease = (t: number) => 1 - Math.pow(1 - p.constrain(t, 0, 1), 3)

      p.setup = () => {
        const w = Math.max(container.clientWidth, 280)
        const canvas = p.createCanvas(w, height)
        canvas.parent(container)
        recompute()
      }

      const drawGrid = () => {
        p.textSize(11)
        for (let t = 0; t <= 4; t++) {
          const gx = pad.left + ((p.width - pad.left - pad.right) * t) / 4
          p.stroke('#eef2f7')
          p.strokeWeight(1)
          p.line(gx, pad.top, gx, height - pad.bottom)
          p.noStroke()
          p.fill('#64748b')
          p.textAlign(p.CENTER, p.TOP)
          p.text(fmtPct(p.lerp(xMin, xMax, t / 4)), gx, height - pad.bottom + 9)

          const gy = pad.top + ((height - pad.top - pad.bottom) * t) / 4
          p.stroke('#eef2f7')
          p.strokeWeight(1)
          p.line(pad.left, gy, p.width - pad.right, gy)
          p.noStroke()
          p.fill('#64748b')
          p.textAlign(p.RIGHT, p.CENTER)
          p.text(compact(p.lerp(yMax, yMin, t / 4)), pad.left - 12, gy)
        }
        p.fill('#334155')
        p.textSize(12)
        p.textStyle(p.BOLD)
        p.textAlign(p.CENTER, p.BOTTOM)
        p.text('Risco (PD média)', (pad.left + p.width - pad.right) / 2, height - 3)
        p.push()
        p.translate(15, (pad.top + height - pad.bottom) / 2)
        p.rotate(-p.HALF_PI)
        p.text('Retorno', 0, 0)
        p.pop()
        p.textStyle(p.NORMAL)
      }

      const detectHover = () => {
        if (pinned !== null) return
        hovered = null
        let best = 16
        for (let i = 0; i < data.length; i++) {
          const d = p.dist(p.mouseX, p.mouseY, plotX(data[i].pd_medio), plotY(data[i].rentabilidade))
          if (d < best) {
            best = d
            hovered = i
          }
        }
      }

      const drawTooltip = (i: number) => {
        const d = data[i]
        const lines = [`Decil ${d.decil}`, `Risco (PD): ${fmtPct(d.pd_medio)}`, `Retorno: ${fmtNum(d.rentabilidade)}`, `Clientes: ${int(d.client_count)}`]
        p.textSize(12)
        const w = Math.max(...lines.map((l) => p.textWidth(l))) + 22
        const h = lines.length * 18 + 14
        let tx = plotX(d.pd_medio) + 16
        let ty = plotY(d.rentabilidade) - h - 12
        if (tx + w > p.width - 4) tx = plotX(d.pd_medio) - w - 16
        if (ty < 4) ty = plotY(d.rentabilidade) + 16
        tx = p.constrain(tx, 4, p.width - w - 4)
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
        drawGrid()
        detectHover()

        const elapsed = p.millis() - entryStart
        const stagger = 90
        const perDur = 520
        const active = pinned ?? hovered

        p.noFill()
        p.strokeWeight(2.5)
        for (let i = 1; i < data.length; i++) {
          const segProg = ease((elapsed - (i - 1) * stagger) / perDur)
          if (segProg <= 0) break
          const x1 = plotX(data[i - 1].pd_medio)
          const y1 = plotY(data[i - 1].rentabilidade)
          const x2 = plotX(data[i].pd_medio)
          const y2 = plotY(data[i].rentabilidade)
          const c = p.lerpColor(colorFor(i - 1), colorFor(i), 0.5) as p5.Color
          c.setAlpha(150)
          p.stroke(c)
          p.line(x1, y1, p.lerp(x1, x2, segProg), p.lerp(y1, y2, segProg))
        }

        for (let i = 0; i < data.length; i++) {
          const prog = ease((elapsed - i * stagger) / perDur)
          if (prog <= 0) continue
          const x = plotX(data[i].pd_medio)
          const y = plotY(data[i].rentabilidade)
          const isActive = i === active
          const base = 5.5
          const pulse = isActive ? 2.2 * (0.5 + 0.5 * Math.sin(p.frameCount * 0.18)) : 0
          const r = (base + (isActive ? 3 : 0) + pulse) * prog
          if (isActive) {
            p.noFill()
            p.stroke(colorFor(i))
            p.strokeWeight(1.5)
            p.circle(x, y, r * 2 + 12)
          }
          p.noStroke()
          p.fill(colorFor(i))
          p.circle(x, y, r * 2)
          p.fill(255)
          p.circle(x, y, r)
        }

        if (active !== null && (elapsed - active * stagger) / perDur > 0.6) drawTooltip(active)
      }

      p.mousePressed = () => {
        if (p.mouseX < 0 || p.mouseY < 0 || p.mouseX > p.width || p.mouseY > height) return
        if (pinned !== null) {
          pinned = null
          return
        }
        if (hovered !== null) pinned = hovered
      }
    }

    const instance = new p5(sketch)
    const observer = new ResizeObserver(() => {
      const w = Math.max(container.clientWidth, 280)
      if (w > 0) instance.resizeCanvas(w, height)
    })
    observer.observe(container)

    return () => {
      observer.disconnect()
      instance.remove()
    }
  }, [points, height])

  return (
    <div
      ref={containerRef}
      className="w-full cursor-pointer"
      style={{ height }}
      role="img"
      aria-label="Curva interativa de risco (PD média) versus retorno por decil"
    />
  )
}
