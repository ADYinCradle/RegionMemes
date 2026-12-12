"""静海无月 / A Sea Without a Moon — original score for DeepSeek Tides.

Run with Python 3.12, NumPy 2 and FFmpeg (libvorbis, libmp3lame). No samples,
soundfonts, MIDI files or network services. Time is measured in eighth notes.
The game changes orchestration at the same position in a 16-bar 12/8 cycle.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/deepseek_tides/sounds/music"
LISTEN = ROOT / "build/music"
RATE = 44100
N = 48 * RATE
T = RATE // 4
TAU = np.pi * 2
STEMS = ("low_tide", "sky_tide", "abyss")
TITLES = ("伏潮", "天汐", "归墟")

# Bass, tenor, and four notes for the divisi. The descending bass in bars 5–8
# answers the rising minor second of the call. Bar 16 leans back into bar 1.
HARMONY = [
    (38, 45, 50, 53, 57, 64), (34, 41, 50, 53, 57, 62),
    (31, 38, 46, 50, 57, 65), (33, 40, 49, 52, 58, 64),
    (38, 45, 50, 53, 57, 62), (36, 43, 48, 53, 57, 64),
    (34, 41, 50, 53, 57, 62), (33, 40, 49, 52, 55, 61),
    (31, 38, 46, 50, 55, 62), (33, 38, 45, 50, 53, 62),
    (39, 46, 51, 55, 58, 65), (36, 43, 48, 52, 55, 62),
    (34, 41, 46, 53, 57, 62), (31, 38, 46, 50, 55, 65),
    (33, 40, 50, 52, 57, 64), (33, 40, 49, 52, 55, 61),
]

# (MIDI pitch, length). Zero = breath. Three connected melodic lines,
# progressively moving from a question into a flying descant and a canon.
CALL = [
    [(69,3),(74,2),(75,1),(74,4),(69,2)],
    [(65,5),(64,1),(62,3),(0,1),(65,2)],
    [(67,3),(69,2),(70,1),(74,3),(72,2),(70,1)],
    [(69,6),(73,3),(0,2),(69,1)],
    [(74,4),(75,1),(74,1),(69,3),(65,2),(64,1)],
    [(65,3),(69,3),(72,4),(69,2)],
    [(70,3),(69,2),(65,1),(62,3),(65,2),(67,1)],
    [(64,5),(62,1),(61,4),(0,2)],
    [(62,3),(67,3),(70,3),(69,2),(67,1)],
    [(65,4),(64,2),(62,3),(0,1),(69,2)],
    [(70,3),(75,2),(77,1),(75,3),(70,2),(67,1)],
    [(72,6),(76,4),(74,1),(72,1)],
    [(74,3),(77,3),(81,4),(79,2)],
    [(77,3),(74,2),(70,1),(67,3),(69,2),(70,1)],
    [(69,4),(64,2),(62,4),(64,2)],
    [(61,5),(64,1),(69,3),(0,2),(73,1)],
]
FLIGHT = [
    [(74,6),(81,3),(82,2),(81,1)], [(77,4),(76,2),(74,3),(69,2),(72,1)],
    [(74,3),(79,2),(81,1),(82,3),(81,2),(79,1)], [(76,3),(73,3),(69,4),(72,1),(73,1)],
    [(74,2),(77,1),(81,4),(79,1),(77,1),(76,2),(74,1)], [(72,5),(69,1),(72,3),(76,3)],
    [(77,4),(81,2),(82,3),(81,2),(77,1)], [(76,3),(74,3),(73,5),(0,1)],
    [(79,6),(77,2),(74,1),(70,3)], [(69,2),(74,1),(77,5),(76,1),(74,3)],
    [(75,3),(77,3),(79,3),(82,2),(81,1)], [(79,6),(76,3),(72,3)],
    [(74,3),(77,3),(81,5),(82,1)], [(79,3),(77,2),(74,1),(70,3),(67,3)],
    [(69,3),(74,2),(76,1),(77,3),(76,2),(74,1)], [(73,6),(69,3),(0,3)],
]
ECLIPSE = [
    [(62,2),(62,1),(69,3),(74,3),(75,2),(74,1)], [(70,5),(69,1),(65,4),(0,2)],
    [(67,3),(74,3),(72,2),(70,1),(69,2),(67,1)], [(73,3),(69,2),(64,1),(61,5),(0,1)],
    [(62,3),(69,2),(70,1),(69,3),(65,2),(62,1)], [(65,3),(69,3),(72,3),(76,3)],
    [(77,3),(74,3),(70,3),(69,2),(65,1)], [(64,3),(67,2),(70,1),(73,3),(76,2),(73,1)],
    [(74,6),(70,3),(67,3)], [(69,6),(65,3),(62,3)],
    [(63,4),(67,2),(70,3),(75,3)], [(76,3),(79,2),(76,1),(72,5),(0,1)],
    [(81,3),(77,3),(74,3),(70,2),(69,1)], [(67,3),(70,2),(74,1),(77,3),(79,2),(77,1)],
    [(76,3),(74,3),(69,3),(64,3)], [(61,5),(64,1),(69,3),(73,2),(0,1)],
]

def hz(key):
    return 440 * 2 ** ((key-69)/12)


def seconds(dur):
    return np.arange(round(RATE*dur), dtype=np.float32) / RATE


def unit(x):
    return x / (np.sqrt(np.mean(x*x)) + 1e-8)


def band(noise, lo, hi):
    f = np.fft.rfftfreq(len(noise), 1/RATE)
    gain = (1 - np.exp(-(f/lo)**4)) * np.exp(-(f/hi)**2)
    return unit(np.fft.irfft(np.fft.rfft(noise) * gain, len(noise))).astype('f')


@lru_cache(None)
def table(part, key):
    # Periodic spectrum. Formant bands stay in place as the choir changes pitch.
    k = np.arange(1, 129)
    f = hz(key)*k
    def bell(center, width):
        return np.exp(-.5*((f-center)/width)**2)
    if part == 'choir':
        spectrum = (.16 + 2.7*bell(690,128) + 1.36*bell(1120,140) + .83*bell(2570,240)) / k**1.05
    elif part == 'mist':
        spectrum = (.1 + 2.8*bell(440,140) + .91*bell(890,135) + .46*bell(2390,270)) / k**1.25
    elif part in ('horn', 'brass'):
        spectrum = (.48 + 1.26*bell(510,280) + .5*bell(990,480)) / k**.78
        spectrum *= np.exp(-(f/(2900 if part == 'brass' else 1450))**2)
    elif part == 'bass':
        spectrum = np.exp(-f/250) / k**1.25
    else:
        spectrum = (.63 + .89*bell(450,192) + .53*bell(1130,205) + .96*bell(2610,550)) / k**.99
        spectrum *= np.exp(-f/(5400 if part in ('bow', 'spiccato') else 2600))
    spectrum[f > 15000] = 0
    bins = np.zeros(1025, dtype=complex)
    bins[1:129] = spectrum * np.exp(1j*(k**1.2 * .13 + np.sin(k*1.86)*.9))
    return unit(np.fft.irfft(bins)).astype('f')


@lru_cache(480)
def tone(part, key, beats, variant):
    rng = np.random.default_rng(137*key + variant + 11*sum(map(ord,part)))
    dur = beats*.25
    if part in ('chime','harp'):
        t = seconds(4 if part == 'chime' else 1.65)
        body = t*0
        modes = (1,2.002,2.98,4.08,5.41,6.78,8.55) if part == 'chime' else (1,2,3.005,4.02,5.01,6.05)
        for i,ratio in enumerate(modes):
            f = hz(key)*ratio
            body += (np.sin(TAU*f*t)*np.cos(TAU*f*t*.00065)*np.exp(-t*(1+i*.57)
                    * (1.27 if part == 'chime' else 3.9))/(1+i*.95))
        body += .065 * rng.standard_normal(len(t)) * np.exp(-t*90)
        return body*np.minimum(t*380,1)*np.minimum((t[-1]-t)*25,1)
    attack, release, count, cents = {
        'choir':(.23,.39,6,15), 'mist':(.33,.52,5,16),
        'bow':(.069,.18,5,11), 'viola':(.14,.27,5,13),
        'horn':(.098,.21,4,8), 'brass':(.04,.15,4,10),
        'spiccato':(.011,.09,3,8), 'bass':(.023,.16,2,2.4)
    }[part]
    attack = min(dur*.38, attack)
    t = seconds(dur + release)
    body = t*0
    wave = table(part,key)
    for i in range(count):
        detune = ((i+.5)/count-.5)*2*cents + rng.uniform(-2,2)
        vib = rng.uniform(4.25,5.8)
        depth = .00024 if part in ('bass','spiccato') else .00074
        # Distinct leaders, vibrato and bow starts in every desk.
        clock = t*(1+detune*.000578)
        clock += depth*np.minimum(t*4,1)*np.sin(TAU*vib*t + rng.random()*TAU)
        clock += rng.uniform(.0002,.0012)*np.exp(-t*16)
        clock += .00038*np.sin(t*4.3 + rng.random()*TAU)
        ix = ((clock*hz(key) + rng.random())*2048).astype('i')
        body += wave[ix & 2047]
    body = unit(body)
    if part in ('bow','spiccato','viola'):
        dust = band(rng.standard_normal(len(t),dtype='f'), 1350, 4100)
        body += (.028+.13*np.exp(-t*33))*dust
    env = np.minimum(t/attack,1)**.83 * np.clip((dur+release-t)/release,0,1)**2
    if part == 'spiccato':
        env *= np.exp(-t*6.5)
    elif part == 'brass':
        env *= .72 + .42*np.exp(-t*4)
    else:
        env *= .90 + .1*np.sin(t*TAU/dur-1.1)
    return (body * env).astype('f')


@lru_cache(None)
def percussion(name, alt):
    rng = np.random.default_rng(1244 + sum(map(ord,name)) + alt)
    t = seconds(3.4)
    noise = rng.standard_normal(len(t), dtype='f')
    if name == 'wash':
        x = band(noise, 4200, 10800)*np.exp(-t*1.68)
        x += .34*band(noise,900,5100)*np.exp(-t*1.9)
        x *= np.minimum(t*45,1)
    elif name == 'riser':
        x = band(noise,1000,7900)*np.exp(-np.abs(t-2.83)*2.5)
        x *= np.clip((3-t)*5,0,1)
    elif name == 'snap':
        x = band(noise,780,7100)*np.exp(-t*12)
        x += 1.5*np.sin(t*TAU*(181+4*alt))*np.exp(-t*17)
        x += .85*band(noise,2800,9100)*np.exp(-abs(t-.023)*48)
    elif name == 'pulse':
        x = band(noise,1800,8400)*np.exp(-t*39)
        x += 1.1*np.sin(t*TAU*(727+13*alt))*np.exp(-t*56)
    else:
        f = {'deep':48.8,'skin':83,'rim':121}[name]*(1+alt*.018)
        clock = TAU*f*(t + .018*(1-np.exp(-48*t)))
        x = 1.8*np.sin(clock)*np.exp(-t*f*.073)
        for ratio, amplitude in [(1.51,.88),(2.08,.46),(2.59,.38),(3.77,.24),(5.21,.16)]:
            x += amplitude*np.sin(clock*ratio+.37)*np.exp(-t*(3+ratio*3.2))
        x += .66*band(noise,220,2400)*np.exp(-t*23)
        x += .37*band(noise,1900,6200)*np.exp(-t*66)
    x = x*np.minimum(1,t*800)*np.minimum(1,(t[-1]-t)*5)
    return x.astype('f')

class Orchestra:
    def __init__(self, movement):
        self.rng = np.random.default_rng(820+movement)
        self.dry = np.zeros((2,N),dtype='f')
        self.send = np.zeros(N,dtype='f')

    def mix(self, at, x, level, pan, room):
        start = round(at*T) % N
        count = min(N-start, len(x))
        stereo = np.sqrt([1-pan,1+pan]).astype('f') * level
        # Write release tails through the loop boundary instead of cutting them.
        for dest, source in ((slice(start,start+count), x[:count]),(slice(0,len(x)-count), x[count:])):
            self.dry[:,dest] += stereo[:,None]*source
            self.send[dest] += level*room*source

    def play(self, part, at, key, beats, level, pan=0, room=.37):
        n = int(self.rng.integers(0, 3))
        timing = self.rng.uniform(-.032,.032)
        sample = tone(part, key, beats, n)
        self.mix(at+timing, sample, level*self.rng.uniform(.94,1.05), pan, room)

    def hit(self, name, at, level, pan=0):
        variant = int(self.rng.integers(0, 3))
        self.mix(at+self.rng.uniform(-.028,.028), percussion(name,variant), level, pan,
                 .18 if name == 'deep' else .45)

    def render(self):
        f = np.fft.rfftfreq(N,1/RATE)
        wet = np.fft.rfft(self.send)
        # Diffuse stereo hall. Early reflections and a band-limited, damped tail.
        for side in range(2):
            rng = np.random.default_rng(135+side)
            t = seconds(4.5)
            ir = rng.standard_normal(len(t),dtype='f') * np.exp(-t*2.06) * np.clip((t-.036)*21,0,1)
            ir /= np.linalg.norm(ir)
            for delay, volume in ((.029,.38),(.081,.34),(.136,.25),(.28,.23),(.375,.16)):
                ir[round(RATE*(delay+side*.008))] += volume
            hall = np.fft.rfft(ir,n=N) * np.exp(-(f/4500)**2) * (1-np.exp(-(f/190)**2))
            channel = np.fft.rfft(self.dry[side]) + wet*hall
            # Leave room for the metallic parry cue and remove subsonic rumble.
            channel *= (1-np.exp(-(f/29)**6))*(1-.18*np.exp(-((f-330)/180)**2))
            self.dry[side] = np.fft.irfft(channel,n=N)
        return self.dry.T.copy()


def whale(o, at, key, gain, pan):
    # A low rising fifth and a distant, delayed answer.
    t = seconds(3.95)
    pitch = np.interp(t,[0,.38,1.13,2,2.9,3.95],[-7,-6.3,0,.11,-.27,-2])
    phase = (TAU/RATE*np.cumsum(hz(key+pitch+.055*np.sin(24*t)))).astype('f')
    env = np.sin(np.pi*t/t[-1])**2
    cry = env*(np.sin(phase)+.42*np.sin(2*phase)+.13*np.sin(3*phase))
    o.mix(at,cry,gain,pan,.97)
    o.mix(at+3,cry,.45*gain,-pan,.91)


def score(movement):
    o = Orchestra(movement)
    play, hit = o.play, o.hit
    line = (CALL,FLIGHT,ECLIPSE)[movement]
    for bar, chord in enumerate(HARMONY):
        start = 12*bar
        bass, fifth, low, mid, high, top = chord
        breath = bar in (3,7,11,15)
        # The left and right desks move separately. Each bar has a different weight.
        swell = (1,.9,.98,.87,1,.96,1.06,.86,.78,.76,.94,1,1.12,1.07,1.04,.87)[bar]
        play('bass', start, bass if bass < 35 else bass-12, 10.9, .126*swell, 0,.04)
        play('viola', start, bass, 11.85, .084*swell,-.1)
        for j, note in enumerate((low,mid,high)):
            play('viola',start, note, 11.7, .048*swell,(-.59,.29,.66)[j],.48)
        play('mist',start+.35,top,10.6,.047*swell,-.36,.78)
        if movement >= 1 or bar >= 8:
            for j, note in enumerate((low,mid,high)):
                play('choir' if movement == 2 else 'mist',start+.16,note+12,10.9,
                     (.029,.046,.066)[movement]*swell,(-.54,.43,-.12)[j],.7)
        # The signature A-D-Eb-D turn, then its double-time variation.
        beat = 0
        for key, length in line[bar]:
            if key:
                vol = swell * (1 if length >= 3 else .83 if length == 2 else .68)
                if movement == 0:
                    play('horn', start+beat, key-12, length, .162*vol,-.07,.48)
                    play('bow', start+beat+.06, key, length,.068*vol,.25,.57)
                elif movement == 1:
                    play('bow', start+beat, key, length, .134*vol,-.17,.53)
                    play('choir', start+beat, key, length,.105*vol,.23,.75)
                else:
                    play('brass', start+beat, key-12, length,.169*vol,.12,.38)
                    play('bow', start+beat, key, length,.118*vol,-.22,.56)
                if beat == 0 and (bar%2 == 0 or movement == 1):
                    play('chime', start+beat, key+(12 if key<74 else 0), 2,.103*vol,.4,.76)
            beat += length
        assert beat == 12
        # Long countermelody under the descant, and a delayed high answer in III.
        if movement == 1:
            for b, k in ((0,low),(6,mid)):
                play('horn',start+b,k,5.7,.103,-.24,.54)
        if movement == 2 and bar not in (3,7,15):
            beat = 0
            for key, length in CALL[bar][:3]:
                if key:
                    play('choir',start+beat+3,key,length,.076,.34,.68)
                beat += length

        # Low string strokes, grouped 3+3+2+2+2 against the compound metre.
        pattern = ((0,3,6,8,10),(0,2,3,5,6,8,9,10,11),
                   (0,1,2,3,4,5,6,7,8,9,10,11))[movement]
        if movement == 0 and bar < 4:
            pattern = (0,3,6,10)
        if bar in (8,9):
            pattern = (0,6,9) if movement != 2 else (0,2,3,6,8,9)
        pitches = (bass,fifth,bass,low,fifth,mid,bass,fifth,low,mid,fifth,low)
        for off in pattern:
            if bar == 15 and off >= 9:
                continue
            weight = 1 if off in (0,6) else .84 if off in (3,9) else .58
            play('spiccato',start+off,pitches[off],.84,weight*.151,-.36,.32)
            if movement == 2 or off in (0,6):
                play('spiccato',start+off+.035,pitches[off]+12,.69,weight*.091,.34,.42)

        # Broken harp chords and tiny glints of the porcelain mask.
        arp = (low,mid,high,top,high,mid,low,high,top,low+12,mid+12,high)
        for off in ((2,5,9,11) if movement == 0 else range(12)):
            if bar == 15 and off >= 9:
                continue
            play('harp',start+off,arp[off]+12,1,(.095,.102,.062)[movement],
                 -.54 if off < 6 else .56,.61)
        if bar in (3,7,11,15):
            hit('riser',start,.034 if movement == 0 else .057,-.22)
        if bar in (0,4,10,12):
            hit('wash',start,.068,.2)

        # Low drums use space as part of the rhythm. The last two bars pull back.
        if bar not in (9,15):
            hit('deep',start,.35)
            if movement or bar%2:
                hit('deep',start+6,.265)
        if bar != 9:
            for off in ((3,10) if movement == 0 else (2,3,5,8,9,11)):
                if bar == 15 and off >= 9:
                    continue
                hit('skin',start+off,.235 if off in (3,9) else .142,.31 if off>6 else -.24)
        if movement > 0:
            for off in (1,4,7,10):
                hit('pulse',start+off,.045,-.59)
        if movement == 2:
            for off in (3,9):
                if bar == 15 and off == 9:
                    continue
                hit('snap',start+off,.138,.16)
            if breath:
                for n in range(6):
                    hit('rim',start+9+n*.5,.053+.025*n, .48-n*.12)
            for off in ((0,6) if bar%2 == 0 else (0,3,8)):
                play('brass',start+off,bass,2,.136,-.09,.29)

    for at, key, pan in ((-3,62,-.52),(44,57,.55),(92,62,-.37),(141,65,.35)):
        whale(o,at,key,.101 if movement == 0 else .079,pan)
    raw = o.render()
    # Gentle saturation on the shared mix bus, no loop-end fades.
    mix = .85*np.tanh(raw*(.195/np.std(raw)))
    print(STEMS[movement], 'RMS',round(float(np.std(mix)),3),'peak',round(float(abs(mix).max()),3),flush=True)
    np.save(LISTEN/(STEMS[movement]+'.npy'), mix)


def encode(samples, dest, title, codec):
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0',
                    '-metadata','title='+title,'-metadata','album=DeepSeek Tides',
                    '-c:a',codec,'-q:a','5' if codec == 'libvorbis' else '2',str(dest)],
                   input=samples.astype('<f4').tobytes(),check=True)


def finish():
    album = []
    for index,stem in enumerate(STEMS):
        data = np.load(LISTEN/(stem+'.npy'))
        encode(data, ASSETS/(stem+'.ogg'), '静海无月 · '+TITLES[index], 'libvorbis')
        album.append(data)
    listening_copy(album)


def listening_copy(album):
    # Give the standalone recording a resolution, absent in the loopable cuts.
    end = Orchestra(3)
    end.hit('deep',0,.35)
    end.hit('wash',0,.052)
    for i,key in enumerate((38,45,50,53,57,64)):
        end.play('viola',.12+i*.12,key,11,.068,.16*i-.45,.65)
    for note in (62,69,74):
        end.play('mist',.25,note,10,.06,.21,.74)
    end.play('chime',.1,74,2,.14,-.31,.68)
    tail = end.render()*.45
    # Fade into the next pickup at its exact musical position, preserving all downbeats.
    for left,right in zip(album,album[1:]+[tail]):
        n = round(.05*RATE) if right is tail else T
        f = (.5-.5*np.cos(np.linspace(0,np.pi,n)))[:,None]
        left[-n:] = (1-f)*left[-n:] + f*right[-n:]
    track = np.concatenate(album+[tail[:RATE*7]])
    track[:T] *= np.linspace(0,1,T)[:,None]
    track[-RATE:] *= np.linspace(1,0,RATE)[:,None]
    encode(track,LISTEN/'A-Sea-Without-a-Moon.mp3','静海无月', 'libmp3lame')


if __name__ == '__main__':
    LISTEN.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(score,range(3)))
    finish()
