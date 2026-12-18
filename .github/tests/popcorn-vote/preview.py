"""Attach a fixture's sample metadata only to the disposable movie-night test."""
import json
import platform
import subprocess
from pathlib import Path

SAMPLES = [["Ponyo","mikKSEdk5kLhflWXbp4S5mmHsDo.jpg",100],["Porco Rosso","byKAndF6KQSDpGxp1mTr23jPbYp.jpg",93],["Spirited Away","39wmItIWsg5sZMyRUHLkWBcuVCM.jpg",124],["Arrietty","oc2OB2KDmSRDMelKEAA1n4YRQL0.jpg",94],["My Neighbor Totoro","rtGDOeG9LzoerkDGZF9dnVeLppL.jpg",86],["Howl's Moving Castle","TkTPELv4kC3u1lkloush8skOjE.jpg",119]]

def prepare():
    if platform.machine() != "x86_64":
        return
    js = """
    const fs = require("node:fs");
    const db = require('better-sqlite3')('/data/popcornvote.sqlite');
    const samples = JSON.parse(process.argv[1]);
    fs.mkdirSync('/data/covers', {recursive:true});
    Promise.all(samples.map(async ([title, image, minutes], idx) => {
        const name = String(idx).padStart(16, '0') + '.jpg';
        for(const format of ['w500', 'w600_and_h900_bestv2', 'original']) {
            try {
                const r = await fetch('https://image.tmdb.org/t/p/'+format+'/'+image,
                                      {signal:AbortSignal.timeout(6000), redirect:'error'});
                if(!r.ok || !r.headers.get('content-type')?.startsWith('image/jpeg')) continue;
                const bytes = Buffer.from(await r.arrayBuffer());
                if (bytes.length > 3000000 || bytes.length < 5000) continue;
                fs.writeFileSync('/data/covers/'+name, bytes);
                db.prepare('UPDATE movies SET poster_file=?, runtime=?, genres=? WHERE title=?')
                    .run(name, minutes, 'Animation, Family, Fantasy', title);
                console.log('Prepared fixture poster', title, bytes.length);
                return;
            } catch {}
        }
        console.log('No example cover for', title);
    })).then(()=>db.close());
    """
    subprocess.run(["docker", "exec", "popcorn-vote-host", "docker", "exec",
                    "denny-popcorn-vote_web_1", "node", "-e", js, json.dumps(SAMPLES)], check=True)

def capture(page, folder, name):
    if platform.machine() == "x86_64":
        page.screenshot(path=Path(folder, "screens", name + ".png"))
