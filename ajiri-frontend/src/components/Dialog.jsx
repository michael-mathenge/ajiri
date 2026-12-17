import { useId } from 'react'
import { Button, Modal } from '@heroui/react'
import { X } from 'lucide-react'

// Load dialog primitives only with screens that use them.
// see docs/CONCEPTS.md#schema-forms
export default function Dialog({
  trigger,
  title,
  description,
  children,
  open,
  onOpenChange,
}) {
  const descriptionId = useId()
  // Without `open` the trigger owns the state; with it the page does.
  const state =
    open === undefined ? undefined : { isOpen: open, setOpen: onOpenChange }
  return (
    <Modal state={state}>
      {trigger}
      <Modal.Backdrop>
        <Modal.Container>
          <Modal.Dialog aria-describedby={descriptionId}>
            <Button
              slot="close"
              isIconOnly
              variant="ghost"
              aria-label="Close dialog"
              className="absolute end-3 top-3 min-h-11 min-w-11"
            >
              <X size={20} aria-hidden="true" />
            </Button>
            {/* End padding keeps a long title clear of the close button. */}
            <Modal.Header className="pe-14">
              <Modal.Heading>{title}</Modal.Heading>
              <p id={descriptionId} className="muted mt-2">
                {description}
              </p>
            </Modal.Header>
            <Modal.Body>{children}</Modal.Body>
          </Modal.Dialog>
        </Modal.Container>
      </Modal.Backdrop>
    </Modal>
  )
}
