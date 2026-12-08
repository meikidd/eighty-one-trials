import { t, type StringKey } from '../i18n';
import { LEVEL_ORDER } from '../data/levels';
import type { Difficulty, LevelId } from '../sim/types';
// the name and the seal's characters are pictures written in their fonts by tools/cut_icons.py ("menu"), so they look
// the same on every device without shipping a font; the ink stroke behind them is a picture too, drawn by the stylesheet
import nameArt from './art/title-name.webp';

/**
 * Level select, over the title art (the pilgrims round the lantern on a cliff): the game's name at the top left, over
 * an ink stroke with the subtitle as a seal, and along the bottom, under the figures, one row of the three trials (a
 * small scroll each, the level's map beside its name) with the difficulty at its end.
 */
export function levelSelect(onStart: (level: LevelId, diff: Difficulty) => void, initialDiff: Difficulty): HTMLElement {
  let diff = initialDiff;
  const root = document.createElement('div');
  root.className = 'menu';
  const head = document.createElement('div');
  head.className = 'menu-head';
  head.innerHTML =
    `<i class="stroke" aria-hidden="true"></i><h1><img class="name" src="${nameArt}" alt="${t('title')}"></h1>` +
    `<p class="seal" role="img" aria-label="${t('subtitle')}"></p>`;

  const row = document.createElement('div');
  row.className = 'menu-row';
  LEVEL_ORDER.forEach((id, i) => {
    const c = document.createElement('button');
    c.className = `level ${id}`;
    c.innerHTML =
      `<i class="thumb"></i><span class="words"><span class="num">第${'一二三'[i]}难</span>` +
      `<b>${t(`level.${id}` as StringKey)}</b><span class="sub">${t(`level.${id}.sub` as StringKey)}</span></span>`;
    c.onclick = () => onStart(id, diff);
    row.append(c);
  });

  const diffs = document.createElement('div');
  diffs.className = 'diffs';
  const label = document.createElement('span');
  label.textContent = t('difficulty');
  const btnRow = document.createElement('div');
  const btns: HTMLButtonElement[] = [];
  (['story', 'normal', 'hard'] as Difficulty[]).forEach((d) => {
    const b = document.createElement('button');
    b.className = 'btn';
    b.textContent = t(`diff.${d}` as StringKey);
    b.onclick = () => {
      diff = d;
      btns.forEach((x) => x.classList.toggle('on', x === b));
    };
    b.classList.toggle('on', d === diff);
    btns.push(b);
    btnRow.append(b);
  });
  diffs.append(label, btnRow);
  row.append(diffs);

  root.append(head, row);
  return root;
}
