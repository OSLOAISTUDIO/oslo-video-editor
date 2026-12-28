import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

// Guia de marca OSLO.: branco, Azure só para ação, cantos retos, sem sombra, hierarquia por escala e nunca por peso.
const inter = '"Inter", -apple-system, "Segoe UI", sans-serif';
const heading = (n: number) => [`--text-heading-${n}-weight`, 'var(--font-weight-normal)'];

export const osloTheme = defineTheme({
  name: 'oslo',
  extends: neutralTheme,
  tokens: {
    '--font-family-body': inter,
    '--font-family-heading': inter,
    '--color-accent': '#275279',
    '--color-on-accent': '#FFFFFF',
    '--color-accent-muted': '#2752791A',
    '--color-icon-accent': '#275279',
    '--color-text-accent': '#275279',
    '--color-text-primary': '#0A0A0A',
    '--color-text-secondary': '#565654',
    '--color-background-body': '#FFFFFF',
    '--color-background-surface': '#FFFFFF',
    '--color-background-card': '#FFFFFF',
    '--color-background-muted': '#F7F7F5',
    '--color-border': '#EBEBEA',
    '--color-border-control': '#8A8A86',
    '--radius-inner': '0px',
    '--radius-element': '0px',
    '--radius-container': '0px',
    '--radius-page': '0px',
    '--shadow-low': 'none',
    // menus e diálogos ficam por cima da página: uma linha no lugar da sombra
    '--shadow-med': '0 0 0 1px #8A8A86',
    '--shadow-high': '0 0 0 1px #8A8A86',
    '--font-size-base': '1rem',
    '--font-size-sm': '0.875rem',
    '--size-element-md': '44px',
    '--size-element-sm': '36px',
    '--font-weight-semibold': '500',
    '--font-weight-bold': '500',
    ...Object.fromEntries([1, 2, 3].map(heading)),
  },
});
