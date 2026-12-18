# GlassShim

Backfills the iOS 26 "Liquid Glass" SwiftUI/UIKit symbols HermesMobile binds at launch,
so the app can run on iOS 18.

Built with `-module-name SwiftUI` (plus `-module-alias` for Apple's real SwiftUI) so the
mangled symbol names match `_$s7SwiftUI...` exactly. All implementations are identity /
no-op: layout survives, glass decoration is absent.

`targets.txt` is the exact set of symbols the app imports (read from the app's own
`__LINKEDIT` bind table). CI diffs the dylib's exports against it.
