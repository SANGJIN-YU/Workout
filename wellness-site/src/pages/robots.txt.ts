import type { APIRoute } from 'astro';
import { loadFoods } from '../lib/data.mjs';

// 샘플 데이터로 빌드되면 검색엔진 수집을 전부 막는다 (Base.astro 의 noindex 와 같은 기준).
export const GET: APIRoute = ({ site }) => {
  const isSample = loadFoods().meta.isSample;
  const body = isSample
    ? ['User-agent: *', 'Disallow: /', ''].join('\n')
    : [
        'User-agent: *',
        'Allow: /',
        '',
        `Sitemap: ${new URL('sitemap-index.xml', site).href}`,
        '',
      ].join('\n');
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
