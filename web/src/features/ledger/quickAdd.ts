/** The shell owns the quick-entry draft, so page navigation cannot discard it. */
export const QUICK_ADD_EVENT = 'accountbook:quick-add'
export const TRANSACTION_SAVED_EVENT = 'accountbook:transaction-saved'
export function requestQuickAdd() {
  window.dispatchEvent(new Event(QUICK_ADD_EVENT))
}
