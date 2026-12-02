import { useEffect, useSyncExternalStore } from 'react';
import { ModalOverlay, Modal, Dialog } from 'react-aria-components';
import { UNSAFE_PortalProvider } from 'react-aria';
import { Button } from '@/components/base/buttons/button';
import { actorPopupSnapshot, subscribeActorPopup, closeActorPopup, openActorPopup } from '../../actor-popup';
import './actor-popup.css';
import { overlayHost } from './overlay-host';

export function ActorPopup() {
  const popup = useSyncExternalStore(subscribeActorPopup, actorPopupSnapshot);
  useEffect(() => {
    const click = (event: MouseEvent) => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const link = event.target instanceof Element ? event.target.closest('a[href]') : null;
      if (!(link instanceof HTMLAnchorElement) || link.target || link.hasAttribute('download')) return;
      if (openActorPopup(link.href)) { event.preventDefault(); event.stopImmediatePropagation(); }
    };
    document.addEventListener('click', click, true);
    return () => document.removeEventListener('click', click, true);
  }, []);
  return <UNSAFE_PortalProvider getContainer={() => overlayHost([...document.querySelectorAll('dialog[open]')].at(-1) ?? document.activeElement)}>
    <ModalOverlay isOpen={!!popup} onOpenChange={open => { if (!open) closeActorPopup(); }} isDismissable
    className="fixed inset-0 z-dialog flex items-center justify-center bg-scrim p-3">
    <Modal className="flex h-full w-full max-w-screen-2xl flex-col overflow-hidden rounded-2xl border border-separator-border bg-background-full shadow-dropdown">
      <Dialog aria-label="Actor profile" className="flex h-full min-h-0 flex-col outline-none">
        <div className="flex justify-end gap-2 border-b border-separator-border p-2">
          <Button variant="secondary" onClick={closeActorPopup}>Close</Button>
        </div>
        {popup ? <iframe data-actor-popup-frame="" title="Actor profile" aria-label="Actor profile" src={popup.href} className="min-h-0 w-full flex-1 border-0" /> : null}
      </Dialog>
    </Modal>
  </ModalOverlay>
  </UNSAFE_PortalProvider>;
}
