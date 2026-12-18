// GlassShim — iOS 26 "Liquid Glass" API backfill for iOS 18.
//
// Built with `-module-name SwiftUI` and a module alias so the mangled symbols come out
// byte-identical to the ones HermesMobile binds at launch (_$s7SwiftUI...).  Every
// function here is an identity/no-op implementation: layout stays intact, only the
// glass decoration is missing.
//
// Compile (macOS + iOS SDK):
//   xcrun --sdk iphoneos swiftc \
//     -target arm64-apple-ios18.0 -module-name SwiftUI \
//     -module-alias SwiftUIHK=SwiftUI -enable-library-evolution \
//     -emit-library -o GlassShim.dylib Sources/GlassShim.swift

// Apple's real SwiftUI, re-exported by a thin wrapper module. A plain `import SwiftUI`
// here would be a self-import: this module is itself named SwiftUI (needed for mangling).
import SwiftUIExport

import CoreGraphics
import UIKit

// MARK: - SwiftUI.Glass

public struct Glass: Equatable {
    public init() {}
    public static var regular: Glass { Glass() }
    public static var identity: Glass { Glass() }
    public func tint(_ color: Color?) -> Glass { self }
    public func interactive(_ isEnabled: Bool = true) -> Glass { self }
}

// MARK: - SwiftUI.GlassEffectTransition

public struct GlassEffectTransition {
    public init() {}
    public static var identity: GlassEffectTransition { GlassEffectTransition() }
}

// MARK: - SwiftUI.GlassEffectContainer

public struct GlassEffectContainer<Content: View>: View {
    private let content: Content

    public init(spacing: CGFloat? = nil, @ViewBuilder content: () -> Content) {
        self.content = content()
    }

    public var body: some View { content }
}

// MARK: - SwiftUI.ScrollEdgeEffectStyle

public enum ScrollEdgeEffectStyle {
    case soft
}

// MARK: - SwiftUI.ToolbarSpacer

public enum ToolbarSpacerSizing {
    case fixed
    case flexible
}

public struct ToolbarSpacer: View {
    public init(_ sizing: ToolbarSpacerSizing? = nil,
                placement: ToolbarItemPlacement = .automatic) {}

    public var body: some View { EmptyView() }
}

// MARK: - View modifiers

extension View {
    public func glassEffect<S: Shape>(_ glass: Glass = .regular, in shape: S) -> some View {
        self
    }

    public func glassEffectID<ID: Hashable & Sendable>(_ id: ID?,
                                                       in namespace: Namespace.ID) -> some View {
        self
    }

    public func glassEffectTransition(_ transition: GlassEffectTransition) -> some View {
        self
    }

    public func scrollEdgeEffectStyle(_ style: ScrollEdgeEffectStyle?,
                                      for edges: Edge.Set) -> some View {
        self
    }
}

// MARK: - UIKit classes the app binds directly

@objc(UIGlassEffect)
public final class UIGlassEffectShim: UIVisualEffect {}

@objc(UIScrollEdgeEffectStyle)
public final class UIScrollEdgeEffectStyleShim: NSObject {}
