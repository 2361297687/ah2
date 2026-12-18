extends RefCounted
## Both combatants share the same interruptible action clock.
const DURATION=.16
var remaining := 0.
var cast_time := 0.
var release := Callable()

func locked() -> bool:
	return remaining>0. or cast_time>0.

func cast(seconds:float,callback:Callable) -> bool:
	if locked() or seconds<=0. or not callback.is_valid(): return false
	cast_time=seconds
	release=callback
	return true

func clear():
	remaining=0.
	cast_time=0.
	release=Callable()

func interrupt():
	clear()
	remaining=DURATION

func tick(dt:float):
	if remaining>0.:
		remaining=maxf(0.,remaining-dt)
	elif cast_time>0.:
		cast_time=maxf(0.,cast_time-dt)
		if cast_time<=0.:
			var callback=release
			release=Callable()
			if callback.is_valid(): callback.call()

func recoil() -> float:
	var t=DURATION-remaining
	return (.55+.45*smoothstep(0.,.032,t))*(1.-smoothstep(.032,DURATION,t))
