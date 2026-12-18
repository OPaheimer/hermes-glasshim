// GlassShim — iOS 26 "Liquid Glass" API backfill for iOS 18.
//
// Mangling strategy: Swift bakes the module name into every symbol, and the app binds
// names like _$s7SwiftUI5GlassV7regularACvgZ.  A module literally named `SwiftUI`
// cannot import Apple's SwiftUI (self-import / circular module dependency), so instead
// this module is named `ShimUIX` — exactly 7 characters, same as `SwiftUI` — and
// `patch_module_name.py` rewrites the literal bytes `7ShimUIX` -> `7SwiftUI` in the
// finished dylib.  Same length, so it is a safe in-place patch.
//
// The `View.…` modifiers cannot be byte-patched that way (Swift abbreviates an extension
// declared in the protocol's own module to `AA`, but spells a foreign module out), so
// those four carry the exact target symbol via @_silgen_name.
//
// Every implementation is identity / no-op: layout survives, glass decoration is absent.

import SwiftUI
import UIKit
import CoreGraphics

// MARK: - SwiftUI.Glass

public struct Glass: Equatable {
    public init() {}
    public static var regular: Glass { Glass() }
    public static var identity: Glass { Glass() }
    public func interactive(_ isEnabled: Bool = true) -> Glass { self }
}

extension Glass {
    // Apple's mangling substitutes `A` for its own module; ours would spell `7SwiftUI`
    // around the imported `Color`, so pin the exact symbol instead.
    @_silgen_name("$s7SwiftUI5GlassV4tintyAcA5ColorVSgF")
    public func shimTint(_ color: Color?) -> Glass { self }
}

// MARK: - SwiftUI.GlassEffectTransition

public struct GlassEffectTransition {
    public init() {}
    public static var identity: GlassEffectTransition { GlassEffectTransition() }
    public static var materialize: GlassEffectTransition { GlassEffectTransition() }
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

public struct ScrollEdgeEffectStyle: Equatable {
    public init() {}
    public static var soft: ScrollEdgeEffectStyle { ScrollEdgeEffectStyle() }
    public static var hard: ScrollEdgeEffectStyle { ScrollEdgeEffectStyle() }
    public static var automatic: ScrollEdgeEffectStyle { ScrollEdgeEffectStyle() }
}

// MARK: - SwiftUI.TabBarMinimizeBehavior

public struct TabBarMinimizeBehavior: Equatable {
    public init() {}
    public static var automatic: TabBarMinimizeBehavior { TabBarMinimizeBehavior() }
    public static var onScrollUp: TabBarMinimizeBehavior { TabBarMinimizeBehavior() }
}

// MARK: - SwiftUI.ToolbarSpacer

public enum ToolbarSpacerSizing {
    case fixed
    case flexible
}

public struct ToolbarSpacer: ToolbarContent {
    public init(_ sizing: ToolbarSpacerSizing,
                placement: ToolbarItemPlacement) {}

    // Duet binds the ToolbarContent witness table (…VAA0C7ContentAAWP), Hermes only the type.
    public var body: some ToolbarContent { ToolbarItem(placement: .automatic) { EmptyView() } }
}

// Forces the compiler to emit + export the ToolbarSpacer: ToolbarContent witness table,
// which it otherwise elides (nothing in this dylib uses the conformance as a value).
@inline(never)
public func shimToolbarSpacerWitness() -> any ToolbarContent {
    ToolbarSpacer(.fixed, placement: .automatic)
}

// Generic use: passing the metatype through a `T: ToolbarContent` context is what makes the
// compiler materialise the witness table (the existential above did not).
@inline(never)
private func _toolbarContentProbe<T: ToolbarContent>(_: T.Type) -> Int { 0 }

@inline(never)
public func shimToolbarSpacerWitnessGeneric() -> Int {
    _toolbarContentProbe(ToolbarSpacer.self)
}

// MARK: - View modifiers (exact symbol names via @_silgen_name)

extension View {
    @_silgen_name("$s7SwiftUI4ViewPAAE11glassEffect_2inQrAA5GlassV_qd__tAA5ShapeRd__lF")
    public func _shimGlassEffect<S: Shape>(_ glass: Glass = .regular, in shape: S) -> some View {
        self
    }

    @_silgen_name("$s7SwiftUI4ViewPAAE13glassEffectID_2inQrqd__Sg_AA9NamespaceV0F0VtSHRd__s8SendableRd__lF")
    public func _shimGlassEffectID<ID: Hashable & Sendable>(_ id: ID?,
                                                           in namespace: Namespace.ID) -> some View {
        self
    }

    @_silgen_name("$s7SwiftUI4ViewPAAE21glassEffectTransitionyQrAA05GlasseF0VF")
    public func _shimGlassEffectTransition(_ transition: GlassEffectTransition) -> some View {
        self
    }

    @_silgen_name("$s7SwiftUI4ViewPAAE21scrollEdgeEffectStyle_3forQrAA06ScrollefG0VSg_AA0E0O3SetVtF")
    public func _shimScrollEdgeEffectStyle(_ style: ScrollEdgeEffectStyle?,
                                           for edges: Edge.Set) -> some View {
        self
    }
}

// MARK: - Button styles (Claude Duet)

public struct GlassButtonStyle: PrimitiveButtonStyle {
    public init() {}
    public func makeBody(configuration: PrimitiveButtonStyleConfiguration) -> some View {
        configuration.label
    }
}

public struct GlassProminentButtonStyle: PrimitiveButtonStyle {
    public init() {}
    public func makeBody(configuration: PrimitiveButtonStyleConfiguration) -> some View {
        configuration.label
    }
}

// MARK: - More View modifiers (Claude Duet) — exact symbols via @_silgen_name

extension View {
    @_silgen_name("$s7SwiftUI4ViewPAAE22scrollEdgeEffectHidden_3forQrSb_AA0E0O3SetVtF")
    public func shimScrollEdgeEffectHidden(_ hidden: Bool, for edges: Edge.Set) -> some View {
        self
    }

    @_silgen_name("$s7SwiftUI4ViewPAAE22tabBarMinimizeBehavioryQrAA03TabefG0VF")
    public func shimTabBarMinimizeBehavior(_ behavior: TabBarMinimizeBehavior) -> some View {
        self
    }
}

// MARK: - MatchedTransitionSource family (Claude Duet)

public protocol MatchedTransitionSourceConfiguration {}

public struct EmptyMatchedTransitionSourceConfiguration: MatchedTransitionSourceConfiguration {
    public init() {}
}

extension MatchedTransitionSourceConfiguration {
    public func clipShape(_ shape: RoundedRectangle) -> some MatchedTransitionSourceConfiguration {
        self
    }
}

extension View {
    @_silgen_name("$s7SwiftUI4ViewPAAE23matchedTransitionSource2id2in13configurationQrqd___AA9NamespaceV2IDVqd_0_AA012EmptyMatchedeF13ConfigurationVXEtSHRd__AA0mefN0Rd_0_r0_lF")
    public func shimMatchedTransitionSource<ID: Hashable, C: MatchedTransitionSourceConfiguration>(
        _ id: ID,
        in namespace: Namespace.ID,
        configuration: @escaping (inout EmptyMatchedTransitionSourceConfiguration) -> Void
    ) -> some View {
        self
    }
}

// MARK: - MatchedTransitionSource family end

// MARK: - libswift_DarwinFoundation1.dylib backfill

// HermesMobile links /usr/lib/swift/libswift_DarwinFoundation1.dylib, which iOS 18
// does not ship (dyld: "Library missing", SIGABRT at launch).  The app binds only
// these two symbols from it — the Darwin.errno accessors — so we provide them and
// the load command is retargeted at this dylib.

@_silgen_name("$s6Darwin5errnos5Int32Vvg")
public func shimErrnoGet() -> Int32 { __error().pointee }

@_silgen_name("$s6Darwin5errnos5Int32Vvs")
public func shimErrnoSet(_ value: Int32) { __error().pointee = value }

// MARK: - UIKit classes the app binds directly

@objc(UIGlassEffect)
public final class UIGlassEffectShim: UIVisualEffect {}

@objc(UIScrollEdgeEffectStyle)
public final class UIScrollEdgeEffectStyleShim: NSObject {}
