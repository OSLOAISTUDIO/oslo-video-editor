import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {type FormEvent, useState} from 'react';
import {api, errorText, type State} from './api';

/** Primeira tela (sem chave ainda) e página Chave de IA. */
export function KeyPage({state, onSaved}: {state: State; onSaved: (s: State) => void}) {
  const [key, setKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      const s = await api<State>('POST', '/key', {key: key.trim()});
      setKey('');
      setSaved(true);
      onSaved(s);
    } catch (err) {
      setError(errorText(err));
    }
    setBusy(false);
  }

  return (
    <main className="claude">
      <section>
        <Heading level={1}>{state.key ? 'Chave de IA' : 'Conecte a sua chave de IA'}</Heading>
        <Text as="p" color="secondary">O DeepSeek lê a transcrição e decide os cortes, o zoom e os textos. Você usa a sua conta e paga direto a ele pelo que consumir.</Text>
      </section>
      <section>
        <ol>
          <li>Entre em <a href="https://platform.deepseek.com/api_keys" target="_blank" rel="noreferrer">platform.deepseek.com</a> e crie uma chave em API keys.</li>
          <li>Coloque crédito na conta, em Top up.</li>
          <li>Cole a chave aqui.</li>
        </ol>
        <form onSubmit={submit} noValidate>
          <TextInput label="Chave do DeepSeek" type="password" placeholder="sk-" value={key} onChange={setKey}
            description="Fica em um arquivo neste computador e só é enviada ao DeepSeek." />
          {error && <Banner status="error" title={error} />}
          {saved && <Banner status="success" title="Chave conferida e salva." />}
          <div className="row"><Button label={state.key ? 'Trocar chave' : 'Conferir e continuar'} type="submit" variant="primary" isLoading={busy} /></div>
        </form>
      </section>
      {state.key && (
        <section>
          <Heading level={2}>Seus arquivos</Heading>
          <Text as="p" color="secondary">Vídeos, marca e chave ficam nesta pasta. Ao DeepSeek vão a transcrição, os textos da marca e os seus pedidos.</Text>
          <code className="address">{state.folder}</code>
        </section>
      )}
    </main>
  );
}
