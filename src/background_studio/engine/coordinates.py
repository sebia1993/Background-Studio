"""Reference-space mapping; shape centers stretch, stroke sizes do not."""
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Coordinates:
    width: int
    height: int

    @property
    def scale(self): return min(self.width/1500,self.height/1000)

    def point(self,x,y): return x*self.width/1500,y*self.height/1000

    def radius(self,x,y): return x*self.width/1500,y*self.height/1000


def preview_size(size: tuple[int,int],limit: int=960) -> tuple[int,int]:
    ratio=min(1,limit/max(size))
    return tuple(max(1,round(n*ratio)) for n in size)
