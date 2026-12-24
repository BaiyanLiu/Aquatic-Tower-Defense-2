def ed(fn, reps):
	s = open(fn, encoding='utf-8').read()
	for a, b in reps: assert a in s, (fn, a[:70]); s = s.replace(a, b)
	open(fn, 'w', encoding='utf-8', newline='\n').write(s)
