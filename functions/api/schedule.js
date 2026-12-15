/**
 * Cloudflare Pages Function: GET /api/schedule?date=YYYY-MM-DD
 * Ücretsiz, API anahtarsız açık spor kaynaklarından (ESPN & Jolpica F1) canlı fikstür çeker,
 * Türkiye / Avrupa / ABD / Kanada TV & Dijital Platform bilgisiyle zenginleştirir.
 * Gemini kotası kullanmaz, aylık maliyeti 0 TL'dir.
 */

const LEAGUE_BROADCASTS = {
  'tur.1': {
    TR: [{ name: 'beIN Sports 1', type: 'tv', note: 'Uydu / Kablo' }, { name: 'TOD (beIN Connect)', type: 'digital', note: 'Dijital Platform' }],
    FR: [{ name: 'beIN Sports Max', type: 'tv', note: 'Fransa' }],
    US: [{ name: 'beIN Sports USA', type: 'tv', note: 'ABD' }, { name: 'Fanatiz', type: 'digital', note: 'Dijital Platform' }],
    CA: [{ name: 'beIN Sports Canada', type: 'tv', note: 'Kanada' }, { name: 'fuboTV Canada', type: 'digital', note: 'Dijital Platform' }]
  },
  'eng.1': {
    TR: [{ name: 'beIN Sports 3', type: 'tv', note: 'Uydu / Kablo' }, { name: 'TOD', type: 'digital', note: 'Dijital Platform' }],
    GB: [{ name: 'Sky Sports Premier League', type: 'tv', note: 'İngiltere' }, { name: 'NOW TV', type: 'digital', note: 'Dijital Platform' }],
    DE: [{ name: 'Sky Sport Premier League', type: 'tv', note: 'Almanya' }, { name: 'WOW', type: 'digital', note: 'Dijital Platform' }],
    FR: [{ name: 'Canal+ Foot', type: 'tv', note: 'Fransa' }, { name: 'myCANAL', type: 'digital', note: 'Dijital Platform' }],
    US: [{ name: 'USA Network / NBC', type: 'tv', note: 'ABD' }, { name: 'Peacock', type: 'digital', note: 'Dijital Platform' }],
    CA: [{ name: 'fuboTV Canada', type: 'digital', note: 'Kanada' }]
  },
  'esp.1': {
    TR: [{ name: 'S Sport', type: 'tv', note: 'Uydu / Kablo' }, { name: 'S Sport Plus', type: 'digital', note: 'Dijital Platform' }],
    ES: [{ name: 'Movistar LaLiga TV', type: 'tv', note: 'İspanya' }, { name: 'DAZN España', type: 'digital', note: 'Dijital Platform' }],
    GB: [{ name: 'Premier Sports 1', type: 'tv', note: 'İngiltere' }],
    DE: [{ name: 'DAZN Germany', type: 'digital', note: 'Dijital Platform' }],
    US: [{ name: 'ESPN Deportes', type: 'tv', note: 'ABD' }, { name: 'ESPN+', type: 'digital', note: 'Dijital Platform' }],
    CA: [{ name: 'TSN+', type: 'digital', note: 'Kanada' }]
  },
  'ita.1': {
    TR: [{ name: 'S Sport 2', type: 'tv', note: 'Uydu / Kablo' }, { name: 'S Sport Plus', type: 'digital', note: 'Dijital Platform' }],
    IT: [{ name: 'DAZN Italia', type: 'digital', note: 'İtalya' }, { name: 'Sky Sport Calcio', type: 'tv', note: 'İtalya' }],
    GB: [{ name: 'TNT Sports 1', type: 'tv', note: 'İngiltere' }, { name: 'Discovery+', type: 'digital', note: 'Dijital Platform' }],
    US: [{ name: 'Paramount+', type: 'digital', note: 'ABD' }],
    CA: [{ name: 'fuboTV Canada', type: 'digital', note: 'Kanada' }]
  },
  'ger.1': {
    TR: [{ name: 'beIN Sports 4', type: 'tv', note: 'Uydu / Kablo' }, { name: 'Tivibu Spor 1', type: 'tv', note: 'Uydu / IPTV' }, { name: 'TOD', type: 'digital', note: 'Dijital Platform' }],
    DE: [{ name: 'Sky Sport Bundesliga', type: 'tv', note: 'Almanya' }, { name: 'DAZN Germany', type: 'digital', note: 'Dijital Platform' }],
    US: [{ name: 'ESPN+', type: 'digital', note: 'ABD' }],
    CA: [{ name: 'DAZN Canada', type: 'digital', note: 'Kanada' }]
  },
  'uefa.champions': {
    TR: [{ name: 'TRT 1 / TRT Spor', type: 'tv', note: 'Şifresiz TV' }, { name: 'tabii Spor', type: 'digital', note: 'Dijital Platform' }],
    GB: [{ name: 'TNT Sports 1', type: 'tv', note: 'İngiltere' }, { name: 'Discovery+', type: 'digital', note: 'Dijital Platform' }],
    DE: [{ name: 'DAZN Germany', type: 'digital', note: 'Almanya' }],
    FR: [{ name: 'Canal+', type: 'tv', note: 'Fransa' }],
    US: [{ name: 'Paramount+', type: 'digital', note: 'ABD' }],
    CA: [{ name: 'DAZN Canada', type: 'digital', note: 'Kanada' }]
  },
  'nba': {
    TR: [{ name: 'S Sport', type: 'tv', note: 'Uydu / Kablo' }, { name: 'S Sport Plus', type: 'digital', note: 'Dijital Platform' }, { name: 'NBA League Pass', type: 'digital', note: 'Dijital Platform' }],
    GB: [{ name: 'TNT Sports 2', type: 'tv', note: 'İngiltere' }],
    DE: [{ name: 'DAZN Germany', type: 'digital', note: 'Almanya' }],
    US: [{ name: 'ESPN / TNT', type: 'tv', note: 'ABD' }, { name: 'NBA League Pass', type: 'digital', note: 'Dijital Platform' }],
    CA: [{ name: 'TSN / Sportsnet', type: 'tv', note: 'Kanada' }, { name: 'Sportsnet+', type: 'digital', note: 'Dijital Platform' }]
  },
  'ufc': {
    TR: [{ name: 'S Sport Plus', type: 'digital', note: 'Dijital Platform' }],
    GB: [{ name: 'TNT Sports 1', type: 'tv', note: 'İngiltere' }, { name: 'Discovery+', type: 'digital', note: 'Dijital Platform' }],
    DE: [{ name: 'DAZN Germany', type: 'digital', note: 'Almanya' }],
    US: [{ name: 'ESPN', type: 'tv', note: 'ABD' }, { name: 'ESPN+', type: 'digital', note: 'Dijital Platform' }],
    CA: [{ name: 'Sportsnet 360', type: 'tv', note: 'Kanada' }, { name: 'Sportsnet+', type: 'digital', note: 'Dijital Platform' }]
  },
  'f1': {
    TR: [{ name: 'beIN Sports 4', type: 'tv', note: 'Uydu / Kablo' }, { name: 'TOD', type: 'digital', note: 'Dijital Platform' }, { name: 'F1 TV Pro', type: 'digital', note: 'Dijital Platform' }],
    GB: [{ name: 'Sky Sports F1', type: 'tv', note: 'İngiltere' }],
    DE: [{ name: 'Sky Sport F1', type: 'tv', note: 'Almanya' }],
    US: [{ name: 'ESPN', type: 'tv', note: 'ABD' }, { name: 'F1 TV Pro', type: 'digital', note: 'Dijital Platform' }],
    CA: [{ name: 'TSN', type: 'tv', note: 'Kanada' }, { name: 'TSN+', type: 'digital', note: 'Dijital Platform' }]
  }
};

function formatTrTime(iso) {
  try {
    return new Date(iso).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Istanbul' });
  } catch {
    return 'TBA';
  }
}

export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const dateIso = url.searchParams.get('date') || new Date().toISOString().slice(0, 10);
  const espnDate = dateIso.replace(/-/g, '');

  const feeds = [
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/tur.1/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'Trendyol Süper Lig', importance: 'important', key: 'tur.1' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'Premier League', importance: 'important', key: 'eng.1' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'La Liga', importance: 'important', key: 'esp.1' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'Serie A', importance: 'important', key: 'ita.1' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/ger.1/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'Bundesliga', importance: 'important', key: 'ger.1' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'UEFA Şampiyonlar Ligi', importance: 'important', key: 'uefa.champions' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/soccer/eng.2/scoreboard?dates=${espnDate}`, sport: 'futbol', league: 'EFL Championship', importance: 'unimportant', key: 'eng.1' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=${espnDate}`, sport: 'basketbol', league: 'NBA', importance: 'important', key: 'nba' },
    { u: `https://site.api.espn.com/apis/site/v2/sports/mma/ufc/scoreboard?dates=${espnDate}`, sport: 'mma', league: 'UFC', importance: 'important', key: 'ufc' }
  ];

  const results = await Promise.allSettled(feeds.map(async f => {
    const res = await fetch(f.u, { cf: { cacheTtl: 900, cacheEverything: true } });
    if (!res.ok) return [];
    const data = await res.json();
    return (data.events || []).map(ev => ({
      id: `cf-${f.key}-${ev.id}`,
      dateIso,
      sport: f.sport,
      importance: f.importance,
      hasTurkishAthlete: /turk|sengun|aslan|calhanoglu|guler|yildiz|kokcu|sonmez/i.test(ev.name || ''),
      time: formatTrTime(ev.date),
      league: f.league,
      title: ev.name || ev.shortName || 'Müsabaka',
      source: 'live',
      broadcasts: LEAGUE_BROADCASTS[f.key] || {}
    }));
  }));

  const events = [];
  for (const r of results) {
    if (r.status === 'fulfilled' && Array.isArray(r.value)) events.push(...r.value);
  }

  return new Response(JSON.stringify({ date: dateIso, count: events.length, events }), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'public, max-age=900',
      'Access-Control-Allow-Origin': '*'
    }
  });
}
