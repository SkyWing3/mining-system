import { useState } from 'react'
import { Check, Copy, KeyRound } from 'lucide-react'
import { Modal } from '../components/ui/Modal'

export function KeyModal({ apiKey, close }: { apiKey: string; close: () => void }) {
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState('')

  async function copy() {
    try {
      await navigator.clipboard.writeText(apiKey)
      setCopied(true)
    } catch {
      setError('Selecciona y copia la credencial manualmente.')
    }
  }

  return (
    <Modal title="Credencial de la manilla" subtitle="Se muestra una sola vez. Guárdala en la configuración del dispositivo." close={close}>
      <div className="key-content">
        <span className="key-icon" aria-hidden="true"><KeyRound size={22} /></span>
        <p>Cárgala en la manilla junto con el certificado de la central: <code>tools/configure.py --ca secrets/tls/ca.crt --ask-api-key</code> la pide sin mostrarla. Solo viaja cifrada, por <code>wss://</code>.</p>
        <pre className="api-key" tabIndex={0}>{apiKey}</pre>
        <button className="button secondary" onClick={() => void copy()}>
          {copied ? <Check size={16} /> : <Copy size={16} />}
          {copied ? 'Copiada' : 'Copiar credencial'}
        </button>
        {error && <p role="alert">{error}</p>}
        <p className="form-hint">Si la pierdes, puedes generar una nueva desde la lista de manillas. La anterior dejará de funcionar.</p>
      </div>
      <div className="modal-actions"><button className="button primary" onClick={close}>Ya la guardé</button></div>
    </Modal>
  )
}
