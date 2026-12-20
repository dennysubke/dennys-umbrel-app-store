import React, { useId, useState } from 'react';

export const routes = {
  'Sunrise Ridge': {
    area: 'Dolomites, Italy', distance: '8.4', time: '3h 15m', level: 'Moderate',
    colors: ['#ff875a', '#ffe49a', '#ef7351', '#ac4157', '#523354', '#262641'],
    sun: 108, peak: 276,
  },
  'Glacier Lake': {
    area: 'Banff, Canada', distance: '5.2', time: '1h 40m', level: 'Easy',
    colors: ['#5bb7d0', '#fff4bd', '#65adac', '#34798c', '#144b5f', '#0b3441'],
    sun: 333, peak: 161,
  },
  'Violet Summit': {
    area: 'Valais, Switzerland', distance: '12.8', time: '5h 20m', level: 'Hard',
    colors: ['#8175c5', '#ffc2b9', '#ae77bb', '#7756a0', '#483668', '#29213e'],
    sun: 134, peak: 305,
  },
};

// The landscape changes with the trail. Keep paint IDs unique in Docs, where
// several examples of the same component may be visible on a single page.
function Landscape({ trail }) {
  const id = 'sky-' + useId().replace(/[^a-z0-9]/gi, '');
  const { colors: c, sun, peak } = routes[trail];
  const lake = trail === 'Glacier Lake';
  return (
    <svg viewBox="0 0 440 250" aria-hidden="true" className="landscape" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id={id} x2="0%" y2="100%">
          <stop stopColor={c[0]} />
          <stop offset=".68" stopColor={c[1]} />
        </linearGradient>
      </defs>
      <rect width="440" height="250" fill={'url(#' + id + ')'} />
      <circle cx={sun} cy="91" r="44" fill="#fff5c9" />
      <path d="M-10 78h92q-34-4-38-9Q30 58-10 64M280 41h151q-34-1-42-9q-11-9-26-5q-29 11-83 14M151 72h95q-33-2-42-6t-53 6" fill="white" opacity=".43" />
      <path d="M0 128l48-33 32 19 30-7 32 23 38-41 23 20 34-28 55 42 46-22 41 23 43-34 34 37v98H0" fill={c[2]} />
      <g transform={'translate(' + peak + ',42)'}>
        <path d="M-205 134L-104 72 -91 76 -65 41 -52 48 -22 18 -15 20 0 0 35 33 47 30 87 73 97 70 183 144Z" fill={c[3]} />
        <path d="M-120 115L-67 44 -49 54 -91 106 -19 53 -15 23 0 0 -12 64 -61 118Z" fill={c[2]} />
        <path d="M-47 46L-22 18 -15 20 0 0 35 33 47 30 69 54 46 41 37 51 24 31 16 42 0 12 -23 50 -20 31Z" fill="#fff8e4" />
        <path d="M-2 17L4 79 24 95 16 62 37 75 82 114 60 116 5 97Z" fill={c[4]} opacity=".46" />
      </g>
      <path d="M0 121Q50 134 92 161T185 187Q276 189 330 155T440 117V250H0Z" fill={c[4]} />
      {lake ? <>
        <path d="M0 174H440V250H0Z" fill="#69cfc8" />
        <path d="M110 186h176l-54 4 58 7-96-1 35-5zM150 225h97l-35 3zM265 211h59l-31 4z" fill="#d0f0d7" />
      </> : <path d="M266 177Q181 200 245 207T296 231Q237 244 187 258H85Q198 229 242 224T218 212Q135 195 266 177" fill={c[1]} opacity=".75" />}
      <g fill={c[5]}>
        <path d="M0 165Q38 168 79 195T196 250H0ZM440 157Q401 155 352 199T254 250H440Z" />
        {Array.from({ length: 60 }, (_, i) => {
          const x = (i % 30) * 5;
          const h = (1 - x / 184) * (21 + ((i * 73) % 103));
          return <path key={i} transform={'translate(' + (i < 30 ? x : 440 - x) + ',' + (175 + x * .58) + ') scale(' + h / 100 + ')'} d="M0-100L-12-52H-6L-19-24H-11L-26 8H26L11-24H19L6-52H12Z" />;
        })}
      </g>
      <path d="M191 40q8-1 11 5q3-6 10-7m-39 14q5 0 7 3q2-4 7-4" stroke={c[5]} strokeWidth="2" fill="none" />
    </svg>
  );
}

export function Difficulty({ level }) {
  return <span className={'grade ' + level}>{level}</span>;
}

export function TrailCard({ trail, saved = false, showTime = true }) {
  const { area, distance, level, time } = routes[trail];
  const [bookmarked, setBookmarked] = useState(saved);
  return (
    <article className="trail">
      <Landscape trail={trail} />
      <button aria-pressed={bookmarked} aria-label={'Save ' + trail} onClick={() => setBookmarked(!bookmarked)}>
        <svg width="20" height="20" viewBox="0 0 24 24" fill={bookmarked ? '#e33d73' : 'none'} stroke={bookmarked ? '#e33d73' : 'currentColor'} strokeWidth="2" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 21L3 12C-3 5 6-1 12 6C18-1 27 5 21 12Z" />
        </svg>
      </button>
      <div className="details">
        <small>{area}</small>
        <h3>{trail}</h3>
        <footer><Difficulty level={level} /><span>{distance} km</span>{showTime && <span>{time}</span>}</footer>
      </div>
    </article>
  );
}

export function TrailCollection({ title, showTime }) {
  const [selected, select] = useState('All trails');
  const tabs = ['All trails', 'Easy', 'Moderate', 'Hard'];
  return (
    <section className="collection">
      <header>
        <h2>{title}</h2>
        <div className="filters" role="group" aria-label="Filter by difficulty">
          {tabs.map(tab => <button key={tab} aria-pressed={selected === tab} onClick={() => select(tab)}>{tab}</button>)}
        </div>
      </header>
      <div className="cards">
        {Object.keys(routes).filter(name => selected === tabs[0] || selected === routes[name].level)
          .map(name => <TrailCard key={name} trail={name} saved={name === 'Glacier Lake'} showTime={showTime} />)}
      </div>
    </section>
  );
}
