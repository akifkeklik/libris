/**
 * The nine Libris colour themes: eight hues spread evenly around the colour wheel plus a neutral, so no two look alike. Each has a light and a
 * dark variant; the CSS tokens for all eighteen live in `src/app/themes.css`. This module holds what the JS side needs: the ids,
 * the picker swatches, and the migration of palette ids saved by earlier versions.
 */

export const THEME_IDS = [
  'ruby_red',
  'tangerine',
  'amber_gold',
  'emerald',
  'lagoon_teal',
  'cobalt_blue',
  'violet',
  'fuchsia',
  'graphite',
] as const;

export type ThemeId = (typeof THEME_IDS)[number];

export const DEFAULT_THEME: ThemeId = 'lagoon_teal';

/** Palette ids stored by earlier releases, mapped to the closest current theme. */
export const LEGACY_THEME_MAP: Record<string, ThemeId> = {
  // The previous ten themes (muted pastels, several too close to each other).
  cherry_red: 'ruby_red',
  peach_blossom: 'tangerine',
  honey_gold: 'amber_gold',
  sage_garden: 'emerald',
  mint_breeze: 'emerald',
  ocean_mist: 'lagoon_teal',
  indigo_dusk: 'cobalt_blue',
  lavender_dream: 'violet',
  rose_quartz: 'fuchsia',
  graphite_slate: 'graphite',
  // Older releases' palettes.
  ocean_blue: 'cobalt_blue',
  powder_blue: 'lagoon_teal',
  forest_green: 'emerald',
  turquoise: 'lagoon_teal',
  sage: 'emerald',
  lavender: 'violet',
  editorial: 'violet',
  terracotta: 'tangerine',
  peach: 'tangerine',
  amber: 'amber_gold',
  rose: 'fuchsia',
  vanilla_cream: 'amber_gold',
  arctic_sky: 'lagoon_teal',
};

export function isThemeId(value: unknown): value is ThemeId {
  return typeof value === 'string' && (THEME_IDS as readonly string[]).includes(value);
}

/** Resolves a current or legacy palette id; anything else returns null. */
export function normalizeThemeId(value: unknown): ThemeId | null {
  if (isThemeId(value)) return value;
  if (typeof value === 'string' && Object.prototype.hasOwnProperty.call(LEGACY_THEME_MAP, value)) {
    return LEGACY_THEME_MAP[value];
  }
  return null;
}

export interface ThemeSwatch {
  /** Page background, surface and primary accent: what the picker previews. */
  bg: string;
  surface: string;
  primary: string;
  accent: string;
}

/** Must stay in sync with the matching blocks in themes.css (checked by a unit test). */
export const THEME_SWATCHES: Record<ThemeId, { light: ThemeSwatch; dark: ThemeSwatch }> = {
  ruby_red: {
    light: { bg: '#fff8f8', surface: '#ffffff', primary: '#d92641', accent: '#fe8d6a' },
    dark: { bg: '#140d0d', surface: '#201717', primary: '#fe626c', accent: '#ffb7a0' },
  },
  tangerine: {
    light: { bg: '#fef9f6', surface: '#ffffff', primary: '#b45700', accent: '#ea9f3b' },
    dark: { bg: '#140e0b', surface: '#1f1813', primary: '#f27700', accent: '#fabd75' },
  },
  amber_gold: {
    light: { bg: '#fcfaf5', surface: '#ffffff', primary: '#8d6d01', accent: '#bcb64c' },
    dark: { bg: '#120f09', surface: '#1c1912', primary: '#c39806', accent: '#d3cf7f' },
  },
  emerald: {
    light: { bg: '#f7fcf8', surface: '#ffffff', primary: '#04833b', accent: '#56c9a2' },
    dark: { bg: '#0c110d', surface: '#151b16', primary: '#43b966', accent: '#89dfbf' },
  },
  lagoon_teal: {
    light: { bg: '#f5fcfd', surface: '#ffffff', primary: '#077d8c', accent: '#68bde2' },
    dark: { bg: '#091112', surface: '#121b1d', primary: '#09b2c7', accent: '#94d5f3' },
  },
  cobalt_blue: {
    light: { bg: '#f8fafe', surface: '#ffffff', primary: '#0270da', accent: '#98abff' },
    dark: { bg: '#0c1015', surface: '#151a20', primary: '#54a0fe', accent: '#b9c8fe' },
  },
  violet: {
    light: { bg: '#faf9ff', surface: '#ffffff', primary: '#8354de', accent: '#d293f4' },
    dark: { bg: '#100e14', surface: '#1a1820', primary: '#a884ff', accent: '#e4b5ff' },
  },
  fuchsia: {
    light: { bg: '#fef8fc', surface: '#ffffff', primary: '#c1319d', accent: '#fe83b1' },
    dark: { bg: '#130d11', surface: '#1e171c', primary: '#ee5ec7', accent: '#ffb1ca' },
  },
  graphite: {
    light: { bg: '#f8fafe', surface: '#ffffff', primary: '#6b727c', accent: '#afb0ba' },
    dark: { bg: '#0a1018', surface: '#131a25', primary: '#989faa', accent: '#c9cad2' },
  },
};
