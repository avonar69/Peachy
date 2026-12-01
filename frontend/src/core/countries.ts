import { getLanguage } from '../i18n';

const regions = new Map<string, Intl.DisplayNames>();

/** 国家代码仅在展示时展开，编辑框保留原始来源值。 */
export function countryName(value: string, language = getLanguage()): string {
  const country = value.trim();
  if (!/^[a-z]{2}$/i.test(country)) return country;
  try {
    let names = regions.get(language);
    if (!names) { names = new Intl.DisplayNames([language], { type: 'region' }); regions.set(language, names) }
    return names.of(country.toUpperCase()) || country;
  } catch { return country }
}
