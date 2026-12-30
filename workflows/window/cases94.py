"""Frozen actions. Each number is the completed worker count, not a timer."""
# name, fixture, initial W, actions after each completed count.
CASES94=(
 ('plain','timing',False,{}),
 ('learned','timing',True,{}),
 ('plain-pause','timing',False,{1:'plain'}),
 ('renew','timing',True,{1:'renew'}),
 ('withdraw','timing',True,{1:'manual'}),
 ('restart-manual','timing',True,{1:'cold-manual'}),
 ('restart-renew','timing',True,{1:'cold-renew'}),
 ('unwritten','timing',True,{1:'pending'}),
 ('twice','timing',True,{1:'renew',2:'manual'}),
 ('veto','veto',True,{1:'renew'}),
 ('conflict','repeat94',True,{1:'manual',2:'manual',3:'cold-manual'}),
)
NEGATIVE=('stop','stop-model','stop-manual','stop-resume','change-work','change-review',
          'change-point','change-model','change-after')
REPEAT=('2371','B00C B00C B00F A09F A10V','w')
