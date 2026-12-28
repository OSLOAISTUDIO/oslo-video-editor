import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {Selector} from '@astryxdesign/core/Selector';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {type FormEvent, useState} from 'react';
import {api, errorText, type State} from './api';
import {Connect} from './ClaudePage';

const PROVIDERS = [
  {value: 'deepseek', label: 'DeepSeek (recomendado)', keys: 'https://platform.deepseek.com/api_keys'},
  {value: 'claude-code', label: 'Claude Code, com a sua assinatura', keys: ''},
  {value: 'openai', label: 'OpenAI', keys: 'https://platform.openai.com/api-keys'},
  {value: 'gemini', label: 'Google Gemini', keys: 'https://aistudio.google.com/apikey'},
  {value: 'claude', label: 'Claude, com chave de API', keys: 'https://platform.claude.com/settings/keys'},
  {value: 'openrouter', label: 'OpenRouter (vários modelos)', keys: 'https://openrouter.ai/settings/keys'},
  {value: 'outra', label: 'Outra, ou uma no seu computador', keys: ''},
];

/** Primeira tela (sem IA escolhida) e página IA. */
export function AiPage({state, onSaved}: {state: State; onSaved: (s: State) => void}) {
  const {ai} = state;
  const [provider, setProvider] = useState(ai?.provider ?? 'deepseek');
  const [key, setKey] = useState('');
  const [url, setUrl] = useState(ai?.provider === 'outra' ? ai.url : '');
  const [model, setModel] = useState(ai?.model ?? '');
  const [models, setModels] = useState<string[]>();
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const {keys} = PROVIDERS.find(p => p.value === provider)!;
  const local = provider === 'claude-code', other = provider === 'outra', inUse = ai?.provider === provider;

  function pick(value: string) {
    setProvider(value);
    setModel(ai?.provider === value ? ai.model : '');
    setModels(undefined);
    setKey('');
    setError('');
    setSaved(false);
  }

  async function run(what: 'save' | 'models', e?: FormEvent) {
    e?.preventDefault();
    setError('');
    setSaved(false);
    setBusy(what);
    const body = {provider, key: key.trim(), url: url.trim(), model: model.trim()};
    try {
      if (what === 'models') setModels(await api<string[]>('POST', '/ai/models', body));
      else {
        const s = await api<State>('POST', '/ai', body);
        setKey('');
        setSaved(true);
        onSaved(s);
      }
    } catch (err) {
      setError(errorText(err));
    }
    setBusy('');
  }

  return (
    <main className="claude">
      <section>
        <Heading level={1}>{ai ? 'IA' : 'Escolha a sua IA'}</Heading>
        <Text as="p" color="secondary">Ela lê a transcrição e decide os cortes, o zoom e os textos. Recomendamos o DeepSeek pelo custo-benefício, mas você pode usar a que preferir e trocar quando quiser.</Text>
      </section>
      <section>
        <form onSubmit={e => run('save', e)} noValidate>
          <Selector label="IA" options={PROVIDERS.map(({value, label}) => ({value, label}))} value={provider} onChange={v => v && pick(v)} />
          {local ? (
            <>
              <Text as="p" color="secondary">O Claude Code decide a edição dentro da sua assinatura do Claude, sem chave de API. Cada edição espera por ele: deixe-o aberto e peça “decida as edições pendentes do OSLO Video Editor”.</Text>
              <Connect />
            </>
          ) : (
            <>
              {keys && <Text as="p" color="secondary">Crie uma chave em <a href={keys} target="_blank" rel="noreferrer">{new URL(keys).hostname}</a>. A conta é sua, e o uso é pago direto a esse serviço.</Text>}
              {other && <TextInput label="Endereço" placeholder="http://localhost:11434/v1" value={url} onChange={setUrl}
                description="De qualquer serviço compatível com o formato da OpenAI, como Ollama e LM Studio." />}
              <TextInput label="Chave" type="password" value={key} onChange={setKey} isOptional={other}
                description={inUse ? 'Já há uma chave salva. Deixe em branco para manter.' : 'Fica em um arquivo neste computador e só é enviada a esse serviço.'} />
              {provider !== 'deepseek' && (models
                ? <Selector label="Modelo" options={models} value={model} onChange={v => setModel(v ?? '')} hasSearch searchPlaceholder="Buscar" emptySearchText="Nenhum modelo com esse nome" placeholder="Escolha o modelo" />
                : <TextInput label="Modelo" value={model} onChange={setModel} description="Escreva o nome ou veja a lista da sua conta." />)}
              {provider !== 'deepseek' && !models && <div className="row"><Button label="Ver modelos" variant="secondary" isLoading={busy === 'models'} onClick={() => run('models')} /></div>}
            </>
          )}
          {error && <Banner status="error" title={error} />}
          {saved && <Banner status="success" title={local ? 'Pronto. As próximas edições esperam o Claude Code.' : 'IA conferida e salva.'} />}
          <div className="row"><Button label={local ? 'Usar o Claude Code' : 'Conferir e salvar'} type="submit" variant="primary" isLoading={busy === 'save'} /></div>
        </form>
      </section>
      {ai && (
        <section>
          <Heading level={2}>Seus arquivos</Heading>
          <Text as="p" color="secondary">Vídeos, marca e chave ficam nesta pasta. À IA escolhida vão a transcrição, os textos da marca e os seus pedidos.</Text>
          <code className="address">{state.folder}</code>
        </section>
      )}
    </main>
  );
}
