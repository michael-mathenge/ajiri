import { useEffect, useRef, useState } from 'react'
import { Toast, ToastQueue } from '@heroui/react'

export default function ToastMessage({ toast }) {
  // Owned by this mount, so a new session (which remounts ToastProvider)
  // never shows the previous session's messages.
  const [queue] = useState(() => new ToastQueue())
  const shownKey = useRef(null)
  useEffect(() => {
    // Strict mode runs effects twice; a key is only ever queued once.
    if (shownKey.current === toast.key) return
    shownKey.current = toast.key
    queue.add({ title: toast.title, description: toast.description })
  }, [queue, toast])
  return (
    <Toast.Provider placement="bottom end" queue={queue}>
      {({ toast: item }) => (
        <Toast toast={item}>
          <Toast.Content>
            <Toast.Title>{item.content.title}</Toast.Title>
            {item.content.description && (
              <Toast.Description>{item.content.description}</Toast.Description>
            )}
          </Toast.Content>
          {/* HeroUI shows this only on hover; keep it visible for touch and
              keyboard users, at Ajiri's 44px target. */}
          <Toast.CloseButton
            aria-label="Dismiss notification"
            className="pointer-events-auto static ms-auto size-11 opacity-100"
          />
        </Toast>
      )}
    </Toast.Provider>
  )
}
