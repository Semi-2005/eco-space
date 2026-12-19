const $ = (id) => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
const bar = document.querySelector('.bar');
const room = $('sinif');
const law = $('neden');

/* ---------- Kaydırma: logo, üst çubuğun rengi, 290 -> 70 kW, sınıf paneli ---------- */

const SCALE_MAX = 400; // çubuğun temsil ettiği en büyük güç, kW
const themed = [...document.querySelectorAll('main > [data-theme], footer[data-theme]')];
let queued = false;

function onScroll() {
  queued = false;
  const vh = innerHeight;
  // İki ayrı eşik: sınırda küçük kaydırmalar logoyu açıp kapatmasın.
  if (scrollY > 90) bar.classList.add('collapsed');
  else if (scrollY < 40) bar.classList.remove('collapsed');

  const mid = bar.offsetHeight / 2;
  const under = themed.find((s) => {
    const r = s.getBoundingClientRect();
    return r.top <= mid && r.bottom > mid;
  });
  if (under) bar.dataset.theme = under.dataset.theme;

  const box = law.getBoundingClientRect();
  const travel = box.height - vh;
  // Bölüm yapışık değilse (hareket azaltma, çok alçak ekran) son durum gösterilir.
  const sticky = getComputedStyle(law.firstElementChild).position === 'sticky';
  const p = sticky ? clamp((-box.top / travel - 0.12) / 0.66) : 1;
  const kw = Math.round(290 - 220 * p);
  $('kw').textContent = kw;
  // Zaman soldan sağa akar: 290 kW (2024) solda, 70 kW (2029) sağda.
  $('covered').style.right = `${(kw / SCALE_MAX) * 100}%`;

  const grow = calm.matches ? 1 : clamp(1 - room.getBoundingClientRect().top / (vh * 0.75));
  room.style.setProperty('--in', grow);
}
function queueScroll() {
  if (!queued) { queued = true; requestAnimationFrame(onScroll); }
}
addEventListener('scroll', queueScroll, { passive: true });
addEventListener('resize', queueScroll);

/* ---------- Menü (dar ekran) ---------- */

const menu = document.querySelector('.menu');
const setMenu = (open) => menu.setAttribute('aria-expanded', open);
menu.addEventListener('click', () => setMenu(menu.getAttribute('aria-expanded') !== 'true'));
$('nav').addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') { setMenu(false); menu.focus(); }
});

/* ---------- Panel görüntüleri: okul, ofis, koyu tema, İngilizce ---------- */

$('views').addEventListener('change', (e) => {
  for (const picture of document.querySelectorAll('[data-view]')) picture.hidden = picture.dataset.view !== e.target.value;
});

/* ---------- Sınıf canlandırması: süreler varsayılan ayarlar (ışık 10 dk, klima 15 dk) ---------- */

const SVG = 'http://www.w3.org/2000/svg';
const PEOPLE = 26;
const EMPTY_SEATS = new Set([0, 3, 6, 9, 15, 17, 20, 24, 27, 30, 32, 35, 37, 39]); // 40 sıradan 14'ü boş
const DOOR = { x: 587, y: 455 };
const people = [];

for (let i = 0; i < 40; i += 1) {
  const x = 62 + (i % 8) * 64 + (i % 8 > 3 ? 36 : 0);
  const y = 88 + Math.floor(i / 8) * 72;
  const desk = document.createElementNS(SVG, 'rect');
  for (const [k, v] of Object.entries({ class: 'desk', x: x - 22, y: y - 22, width: 44, height: 14, rx: 3 })) desk.setAttribute(k, v);
  $('desks').append(desk);
  if (EMPTY_SEATS.has(i)) continue;
  const dot = document.createElementNS(SVG, 'circle');
  for (const [k, v] of Object.entries({ class: 'person', cx: x, cy: y + 7, r: 11 })) dot.setAttribute(k, v);
  $('people').append(dot);
  people.push({ dot, x, y: y + 7 });
}

const wait = (ms) => new Promise((r) => setTimeout(r, calm.matches ? 0 : ms));
const clockText = (m) => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;
const START = 15 * 60 + 20;

async function runClock(from, to, ms) {
  for (let m = from + 1; m <= to; m += 1) {
    await wait(ms);
    $('clock').textContent = clockText(m);
  }
}

async function leave({ dot, x, y }, delay) {
  await wait(delay);
  if (!calm.matches) {
    const aisle = y + 25;
    const to = (tx, ty) => `translate(${tx - x}px, ${ty - y}px)`;
    const far = Math.hypot(DOOR.x - x, DOOR.y - y);
    await dot.animate(
      [{ transform: 'none' }, { transform: to(x, aisle), offset: 0.12 }, { transform: to(DOOR.x, aisle), offset: 0.65 }, { transform: to(DOOR.x, DOOR.y + 8) }],
      { duration: 700 + far * 1.3, easing: 'ease-in-out', fill: 'forwards' },
    ).finished;
  }
  dot.style.visibility = 'hidden';
  $('count').textContent = --present;
}

let present = PEOPLE;
let empty = false;
const button = $('empty');

async function emptyRoom() {
  button.disabled = true;
  $('outcome').textContent = '';
  const order = [...people].sort((a, b) => Math.hypot(DOOR.x - a.x, DOOR.y - a.y) - Math.hypot(DOOR.x - b.x, DOOR.y - b.y));
  await Promise.all(order.map((person, i) => leave(person, i * 70)));
  await wait(300);
  await runClock(START, START + 10, 110);
  $('light').textContent = 'Kapalı';
  room.classList.add('is-dark');
  room.dataset.theme = 'dark';
  queueScroll();
  await wait(900);
  await runClock(START + 10, START + 15, 110);
  $('ac').textContent = 'Kapalı';
  $('outcome').textContent = 'Işık 15:30’da, klima 15:35’te kapandı. Yoksa ikisi de 18:00’e kadar açık kalacaktı: hesaba göre 7 kWh, 42 TL ve 3,3 kg CO₂ önlendi.';
  button.textContent = 'Yeniden doldur';
  button.disabled = false;
  empty = true;
}

function fillRoom() {
  for (const { dot } of people) {
    dot.getAnimations().forEach((a) => a.cancel());
    dot.style.visibility = '';
  }
  present = PEOPLE;
  $('count').textContent = PEOPLE;
  $('clock').textContent = clockText(START);
  $('light').textContent = 'Açık';
  $('ac').textContent = 'Açık';
  $('outcome').textContent = '';
  room.classList.remove('is-dark');
  room.dataset.theme = 'lamp';
  button.textContent = 'Sınıfı boşalt';
  empty = false;
  queueScroll();
}
button.addEventListener('click', () => (empty ? fillRoom() : emptyRoom()));

/* ---------- Hesaplayıcı: README'deki B204 örneği ---------- */

const KWH_PER_AFTERNOON = 0.4 * 2.5 + 2.5 * (2 + 25 / 60); // ışık 2 sa 30 dk, klima 2 sa 25 dk
const TL_PER_KWH = 5.93;
const CO2_PER_KWH = 0.474;
const WEEKS = 30;
const number = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 0 });

function calculate() {
  const rooms = Number($('rooms').value);
  const days = Number(new FormData($('calc')).get('days'));
  const kwh = KWH_PER_AFTERNOON * rooms * days;
  $('rooms-out').textContent = rooms;
  $('r-kwh').textContent = number.format(kwh);
  $('r-tl').textContent = number.format(kwh * TL_PER_KWH);
  $('r-co2').textContent = number.format(kwh * CO2_PER_KWH);
  $('r-year').textContent = number.format(kwh * TL_PER_KWH * WEEKS);
}
$('calc').addEventListener('input', calculate);
$('calc').addEventListener('submit', (e) => e.preventDefault());

calculate();
onScroll();
