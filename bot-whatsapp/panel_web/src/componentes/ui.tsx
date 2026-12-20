/* Diálogo y panel lateral al modo de shadcn/ui: comportamiento de Radix, aspecto nuestro. */
import * as Radix from '@radix-ui/react-dialog'
import type { ReactNode } from 'react'

interface Props { abierto: boolean; alCambiar: (a: boolean) => void; titulo: string; detalle: ReactNode; children: ReactNode; lado?: boolean }

export function Dialogo({ abierto, alCambiar, titulo, detalle, children, lado }: Props) {
  return (
    <Radix.Root open={abierto} onOpenChange={alCambiar}>
      <Radix.Portal>
        <Radix.Overlay className="fixed inset-0 z-20 bg-tinta/55" />
        <Radix.Content className={`fixed z-20 flex flex-col bg-blanco p-6 shadow-[0_24px_64px_rgb(18_26_46/.24)] ${lado
          ? 'inset-y-0 right-0 w-[min(100vw,460px)]'
          : 'top-1/2 left-1/2 max-h-[90dvh] w-[min(92vw,520px)] -translate-1/2 overflow-y-auto rounded-tarjeta'}`}>
          <Radix.Title className={`text-h2 ${lado ? 'pr-28' : ''}`}>{titulo}</Radix.Title>
          <Radix.Description asChild><div className="mt-2 text-tinta-2">{detalle}</div></Radix.Description>
          {children}
          {lado && <Radix.Close className="boton absolute top-4 right-5 px-4">Cerrar</Radix.Close>}
        </Radix.Content>
      </Radix.Portal>
    </Radix.Root>
  )
}
