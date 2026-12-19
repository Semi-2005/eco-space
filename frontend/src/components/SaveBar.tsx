import { t } from '../i18n'

export type SaveMessage = { ok: boolean; text: string }

type Props = { changes: number; busy: boolean; message: SaveMessage | null; onUndo: () => void }

/** Formun altına yapışan çubuk: yalnızca kaydedilmemiş değişiklik ya da sonuç varken görünür. */
export default function SaveBar({ changes, busy, message, onUndo }: Props) {
  if (changes === 0 && !message) return null
  return (
    <div className={message ? (message.ok ? 'save-bar ok' : 'save-bar failed') : 'save-bar'}>
      <p role={message && !message.ok ? 'alert' : 'status'}>
        {message?.text ?? t(`${changes} değişiklik kaydedilmedi`, `${changes} unsaved change${changes === 1 ? '' : 's'}`)}
      </p>
      {changes > 0 && (
        <>
          <button type="button" className="button secondary inline" onClick={onUndo} disabled={busy}>
            {t('Geri al', 'Undo')}
          </button>
          <button type="submit" className="button inline" disabled={busy}>
            {busy ? t('Kaydediliyor…', 'Saving…') : t('Kaydet', 'Save')}
          </button>
        </>
      )}
    </div>
  )
}
