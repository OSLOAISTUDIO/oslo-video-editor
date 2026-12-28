import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {useState} from 'react';

const COMMAND = `claude mcp add --transport http --scope user oslo-editor ${location.origin}/mcp`;

export function Connect() {
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState('');
  return (
    <>
      <ol>
        <li>Rode o comando abaixo no terminal, uma vez.</li>
        <li>Abra o Claude Code com este editor aberto.</li>
        <li>Peça, por exemplo: “crie um reel com o vídeo que está em Downloads”.</li>
      </ol>
      <code className="address">{COMMAND}</code>
      <div className="row">
        <Button label={copied ? 'Copiado' : 'Copiar comando'} variant="secondary"
          onClick={() => navigator.clipboard.writeText(COMMAND).then(() => setCopied(true), () => setError('Selecione o comando e copie manualmente.'))} />
      </div>
      {error && <Banner status="error" title={error} />}
    </>
  );
}

export function ClaudePage() {
  return (
    <main className="claude">
      <section>
        <Heading level={1}>Edite pelo Claude Code</Heading>
        <Text as="p" color="secondary">Peça edições e ajustes na conversa. Os vídeos e a marca são os mesmos desta página. Quem decide a edição é a IA escolhida em <a href="#/ia">IA</a>, que também pode ser o próprio Claude Code.</Text>
      </section>
      <section>
        <Heading level={2}>Conectar</Heading>
        <Connect />
      </section>
    </main>
  );
}
