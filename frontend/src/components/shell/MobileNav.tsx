/**
 * Purpose: Navigation for narrow viewports, where the sidebar rail is hidden. A
 *          menu button opens a full-height drawer with the same grouped links;
 *          picking one closes it.
 * Inputs:  NAV_GROUPS; current route via <NavLink>.
 * Outputs: A button + a portal-free overlay drawer (only shown < 900px via the
 *          parent's responsive class).
 */
import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { createPortal } from 'react-dom'
import { NavLink } from 'react-router-dom'

import { NAV_GROUPS } from '@/app/nav'
import { cn } from '@/lib/cn'

export function MobileNav() {
  const [open, setOpen] = useState(false)

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label="Abrir menú"
        className="grid size-8 place-items-center rounded-[7px] border border-hair-2 bg-panel-solid text-ink-2"
      >
        <Menu className="size-[17px]" strokeWidth={2} />
      </button>

      {open &&
        createPortal(
          <div className="fixed inset-0 z-50">
            <button
              type="button"
              aria-label="Cerrar menú"
              onClick={() => setOpen(false)}
              className="absolute inset-0 bg-[rgba(20,34,48,0.45)]"
            />
            <nav className="absolute inset-y-0 left-0 flex w-[264px] flex-col gap-0.5 overflow-y-auto border-r border-hair bg-shell px-3 py-4 shadow-[var(--shadow-pop)]">
            <div className="mb-2 flex items-center justify-between px-1.5">
              <span className="text-[12.5px] font-bold tracking-[0.04em]">BLOOM WATCH RD</span>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Cerrar menú"
                className="rounded-[5px] p-1 text-ink-3"
              >
                <X className="size-4" strokeWidth={2} />
              </button>
            </div>
            {NAV_GROUPS.map((group, index) => (
              <div key={group.heading ?? 'root'} className={cn(index > 0 && 'mt-2')}>
                {group.heading && (
                  <p className="px-2 pb-1.5 pt-3 text-[11px] font-bold uppercase tracking-[0.14em] text-ink-3">
                    {group.heading}
                  </p>
                )}
                {group.items.map((item) => (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === '/'}
                    onClick={() => setOpen(false)}
                    className={({ isActive }) =>
                      cn(
                        'flex items-center gap-2.5 rounded-[7px] border-l-2 border-transparent px-2 py-2 text-[13px] text-ink-2',
                        isActive && 'border-l-accent bg-accent-soft font-semibold text-accent',
                      )
                    }
                  >
                    <item.icon className="size-[15px] shrink-0 opacity-70" strokeWidth={2} />
                    {item.label}
                  </NavLink>
                ))}
              </div>
            ))}
          </nav>
        </div>,
          document.body,
        )}
    </>
  )
}
