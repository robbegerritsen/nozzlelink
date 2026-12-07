# One-shot printer control. Examples:
#   make status
#   make ready
#   make home
#   make park
#   make cool

ENDER := ./ender

.PHONY: help status ready connect disconnect home center zmax park cool \
	heaters-off fans-off files open cam install

help:
	@echo "NozzleLink shortcuts"
	@echo "  make install     set up venv + package"
	@echo "  make status      printer status"
	@echo "  make ready       connect + status"
	@echo "  make home        home XYZ"
	@echo "  make center      bed center"
	@echo "  make zmax        Z to max"
	@echo "  make park        Z max + center"
	@echo "  make cool        heaters + fan off"
	@echo "  make open        open OctoPrint UI"
	@echo "  make cam         open webcam URL"
	@echo "  make files       list G-code files"
	@echo ""
	@echo "Or: ./ender <command>   (see ./ender --help)"

install:
	python3 -m venv .venv
	.venv/bin/pip install -e .

status:
	$(ENDER) status

ready:
	$(ENDER) ready

connect:
	$(ENDER) connect

disconnect:
	$(ENDER) disconnect

home:
	$(ENDER) home --axes xyz

center:
	$(ENDER) center

zmax:
	$(ENDER) zmax

park:
	$(ENDER) park

cool:
	$(ENDER) cool

heaters-off:
	$(ENDER) heaters-off

fans-off:
	$(ENDER) fans-off

files:
	$(ENDER) files

open:
	$(ENDER) open

cam:
	$(ENDER) open --cam
