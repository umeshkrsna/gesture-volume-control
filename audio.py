"""Explicit audio adapter. Dry-run is the default; errors are never swallowed."""
import platform
import re
import subprocess

class Audio:
    def __init__(self, enabled=False):
        self.enabled=enabled;self.system=platform.system()
        if not enabled:self.volume=0.35;self.muted=False;return
        if self.system=='Windows':
            from pycaw.pycaw import AudioUtilities
            self.endpoint=AudioUtilities.GetSpeakers().EndpointVolume
            self.volume=self.endpoint.GetMasterVolumeLevelScalar();self.muted=bool(self.endpoint.GetMute())
        elif self.system=='Darwin':
            self.volume=int(self.command(['osascript','-e','output volume of (get volume settings)']))/100
            self.muted=self.command(['osascript','-e','output muted of (get volume settings)']).strip()=='true'
        elif self.system=='Linux':
            text=self.command(['pactl','get-sink-volume','@DEFAULT_SINK@'])
            match=re.search(r'(\d+)%',text)
            if not match:raise RuntimeError('Unable to read PulseAudio/PipeWire sink volume')
            self.volume=min(1,int(match[1])/100)
            self.muted='yes' in self.command(['pactl','get-sink-mute','@DEFAULT_SINK@']).lower()
        else:raise RuntimeError(f'Unsupported audio platform: {self.system}')
        self.original=(self.volume,self.muted)
    @staticmethod
    def command(args):return subprocess.run(args,check=True,capture_output=True,text=True,timeout=2).stdout.strip()
    def apply(self, volume, muted):
        volume=max(0,min(1,volume));muted=bool(muted)
        if self.enabled:
            if self.system=='Windows':self.endpoint.SetMasterVolumeLevelScalar(volume,None);self.endpoint.SetMute(int(muted),None)
            elif self.system=='Darwin':self.command(['osascript','-e',f'set volume output volume {round(volume*100)} output muted {str(muted).lower()}'])
            else:
                self.command(['pactl','set-sink-volume','@DEFAULT_SINK@',f'{round(volume*100)}%'])
                self.command(['pactl','set-sink-mute','@DEFAULT_SINK@','1' if muted else '0'])
        self.volume=volume;self.muted=muted
    def restore(self):
        if self.enabled:self.apply(*self.original)
