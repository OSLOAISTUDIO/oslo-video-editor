import '@fontsource/inter/latin-400.css';
import '@fontsource/inter/latin-500.css';
import '@fontsource/inter/latin-700.css';
import '@fontsource/montserrat/latin-700.css';
import '@fontsource/poppins/latin-700.css';
import '@fontsource/anton/latin-400.css';
import '@fontsource/bebas-neue/latin-400.css';
import '@fontsource/archivo-black/latin-400.css';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import './themes/oslo.css';
import './app.css';
import {InternationalizationProvider} from '@astryxdesign/core/i18n';
import ptBR from '@astryxdesign/core/locales/pt-BR.generated.js';
import {Theme} from '@astryxdesign/core/theme';
import {createRoot} from 'react-dom/client';
import {App} from './App';
import {osloTheme} from './themes/oslo';

createRoot(document.getElementById('root')!).render(
  <InternationalizationProvider locale="pt-BR" messages={{'pt-BR': ptBR}}>
    <Theme theme={osloTheme} mode="light">
      <App />
    </Theme>
  </InternationalizationProvider>,
);
