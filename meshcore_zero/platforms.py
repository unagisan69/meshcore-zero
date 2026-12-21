"""Explicit board profiles; desktop support never guesses SPI/GPIO wiring."""
from dataclasses import dataclass
import re
import subprocess
import time

@dataclass(frozen=True)
class RadioHardware:
    name:str
    bus:int
    reset:int
    busy:int
    irq:int
    tcxo:float

    def options(self):
        return dict(bus_id=self.bus,cs_id=1 if self.name=='cardputer' else 0,cs_pin=-1,
            gpio_chip=0,use_gpiod_backend=True,reset_pin=self.reset,busy_pin=self.busy,
            irq_pin=self.irq,txen_pin=-1,preamble_length=16,sync_word=0x12,
            use_dio2_rf=True,use_dio3_tcxo=True,dio3_tcxo_voltage=self.tcxo)

CARDPUTER=RadioHardware('cardputer',0,26,22,23,3.0)
AIO_V2=RadioHardware('aio-v2',1,25,24,26,1.8)
HARDWARE={p.name:p for p in (CARDPUTER,AIO_V2)}

class AioPower:
    """Hold only the AIO v2 LoRa rail (GPIO16); restore its prior state on close."""
    model='uConsole AIO v2'
    def __init__(self):self.request=None;self.previous=None
    def start(self):
        import gpiod
        from gpiod.line import Direction,Value
        # pinctrl can inspect a free line without changing its electrical state.
        result=subprocess.run(['pinctrl','get','16'],capture_output=True,text=True,timeout=3,check=True)
        match=re.search(r'^16:\s+(ip|op)\s+.*\|\s+(hi|lo)\b',result.stdout)
        if not match:raise RuntimeError('Cannot read AIO v2 LoRa power state')
        self.previous=(match[1],match[2])
        self.request=gpiod.request_lines('/dev/gpiochip0',consumer='meshcore-zero-aio-power',
            config={16:gpiod.LineSettings(direction=Direction.OUTPUT,output_value=Value.ACTIVE)})
        time.sleep(.2)
    def confirm_radio(self,chip):
        if not bytes(chip.readRegister(0x0320,16)).startswith(b'SX126'):
            raise RuntimeError('No SX126x found on AIO v2 SPI1 CE0')
        return self.model
    def close(self):
        if self.request:
            import gpiod
            from gpiod.line import Direction,Value
            try:
                direction,level=self.previous
                self.request.reconfigure_lines({16:gpiod.LineSettings(direction=Direction.OUTPUT if direction=='op' else Direction.INPUT,
                    output_value=Value.ACTIVE if level=='hi' else Value.INACTIVE)})
            finally:self.request.release();self.request=None

async def check_aio_available():
    """Never seize SPI from another radio application."""
    import asyncio
    p=await asyncio.create_subprocess_exec('fuser','/dev/spidev1.0',stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    try:await asyncio.wait_for(p.communicate(),3)
    except BaseException:
        if p.returncode is None:p.kill()
        await p.communicate();raise
    if p.returncode==0:raise RuntimeError('AIO LoRa radio is in use. Close the other radio application first.')
    if p.returncode!=1:raise RuntimeError('Cannot check AIO SPI ownership')
