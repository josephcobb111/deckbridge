# Changelog

## 0.5.0

## What's Changed
* Fix typo setting value axis `major_unit` in `PPTXChartBuilder` by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/26
* Fall back to OAuth flow when Google token refresh raises `RefreshError` by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/27
* Replace `CLAUDE.md` with tool-agnostic `AGENTS.md` and clean up `litellm_config.yaml` by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/28
* Add unit test suite for core, auth, backends, and renderers by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/29
* Add GitHub Actions workflow to run tests on PRs by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/30
* Enhance legends with auto-sizing, right-alignment, borders, and adaptive rows by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/31
* Minor fixes: NaN handling, Python 3.10 metadata, flake8 exclude, cleanup by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/32
* Add section title and chart grid layouts up to 10 charts (keeping `four_chart` as 1x4 and adding `four_chart_stacked` as 2x2) by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/33
* Fix Google Sheets `lineStyle.width` integer typing and consolidate `notebooks/demo.py` with randomized Revenue/Cost data by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/34

**Full Changelog**: https://github.com/josephcobb111/deckbridge/compare/v0.4.0...v0.5.0


## 0.4.0

## What's Changed
* Add execute legend requests for gslides by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/24

**Full Changelog**: https://github.com/josephcobb111/deckbridge/compare/v0.3.1...v0.4.0


## 0.3.1

## What's Changed
* Claude by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/20
* Fix: replace relative imports with absolute imports by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/21
* Pre-commit Hooks Pass by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/22

**Full Changelog**: https://github.com/josephcobb111/deckbridge/compare/v0.3.0...v0.3.1


## 0.3.0

## What's Changed
* Configure theme, layouts by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/16
* Execute deck requests together by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/17
* Add chart types by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/13
* Enable chart overrides by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/18

**Full Changelog**: https://github.com/josephcobb111/deckbridge/compare/v0.2.0...v0.3.0


## 0.2.0

### What's Changed
* Restructure Title Slides by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/5
* Slot name mapping by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/6
* RenderContext class to streamline code by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/7
* Enable Theme text formatting by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/8
* Theme Chart Styling by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/9
* Multiple Series by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/10
* Clean up legend renderer by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/11
* Consistent value axis range by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/12
* Release v0.2.0 by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/14

**Full Changelog**: https://github.com/josephcobb111/deckbridge/compare/v0.1.0...v0.2.0


## 0.1.0

Initial release with proof-of-concept functionality.

### What's Changed
* Skeleton functionality by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/1
* Revision Two Slide Presentation by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/2
* Create Chart Layout Registry by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/3
* Miscellaneous clean-up by @josephcobb111 in https://github.com/josephcobb111/deckbridge/pull/4

### New Contributors
* @josephcobb111 made their first contribution in https://github.com/josephcobb111/deckbridge/pull/1

**Full Changelog**: https://github.com/josephcobb111/deckbridge/commits/v0.1.0
