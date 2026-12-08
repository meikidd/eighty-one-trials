/**
 * Balance report: every level x difficulty x strategy, a few seeds each.
 *
 *     node tools/sim/balance.ts [seeds=3]
 *
 * Targets (docs/DESIGN.md §6, normal difficulty): good wins with 40-80% zen left; average starts losing in the late
 * waves; idle loses within the first 3 waves.
 */
import { Game } from '../../src/sim/game.ts';
import { playOut, type Strategy } from '../../src/sim/bot.ts';
import { LEVEL_ORDER } from '../../src/data/levels.ts';
import type { Difficulty } from '../../src/sim/types.ts';

const seeds = Number(process.argv[2] ?? 3);
const diffs: Difficulty[] = ['story', 'normal', 'hard'];
const strats: Strategy[] = ['good', 'average', 'idle'];

console.log('level   diff    strategy  wins  zen%(avg)  lost at wave  minutes  towers  gold left');
for (const level of LEVEL_ORDER) {
  for (const diff of diffs) {
    for (const s of strats) {
      let wins = 0;
      let zen = 0;
      const lostAt: number[] = [];
      let mins = 0;
      let towers = 0;
      let gold = 0;
      for (let seed = 1; seed <= seeds; seed++) {
        const g = playOut(new Game(level, diff, seed), s, seed);
        if (g.result === 'won') wins++;
        else lostAt.push(g.wave);
        zen += Math.max(0, g.zen) / g.zenMax;
        mins += g.time / 60;
        towers += g.towers.length;
        gold += g.gold;
      }
      console.log(
        `${level.padEnd(8)}${diff.padEnd(8)}${s.padEnd(10)}${`${wins}/${seeds}`.padEnd(6)}${`${Math.round((zen / seeds) * 100)}%`.padEnd(11)}${(lostAt.join(',') || '-').padEnd(14)}${(mins / seeds).toFixed(1).padEnd(9)}${(towers / seeds).toFixed(1).padEnd(8)}${Math.round(gold / seeds)}`,
      );
    }
  }
}
