import Foundation

enum EnhancementMode: String, CaseIterable, Identifiable, Sendable {
    case listing
    case restorationPreview = "restoration_preview"

    var id: String { rawValue }

    var title: String {
        switch self {
        case .listing: "Listing"
        case .restorationPreview: "Restoration Preview"
        }
    }

    var explanation: String {
        switch self {
        case .listing:
            "Condition-safe cleanup. No scratch healing or generative restoration."
        case .restorationPreview:
            "Allows AI super-resolution. Use for private restoration previews, not condition representation."
        }
    }
}

enum EnhancementEngine: String, CaseIterable, Identifiable, Sendable {
    case auto
    case local
    case realESRGAN = "real_esrgan"
    case swin2sr

    var id: String { rawValue }

    var title: String {
        switch self {
        case .auto: "Auto"
        case .local: "Local"
        case .realESRGAN: "Real-ESRGAN"
        case .swin2sr: "Swin2SR"
        }
    }
}

struct EnhancementRequest: Sendable {
    var mode: EnhancementMode = .listing
    var engine: EnhancementEngine = .auto
    var autoRectify = true
    var upscale = 2
    var sharpen = 0.18
    var denoise = 0.08
}

struct EnhancementMetadata: Decodable, Sendable {
    let mode: String
    let engineRequested: String
    let engineUsed: String
    let conditionSafe: Bool
    let rectified: Bool
    let upscale: Int
    let sourceHeight: Int
    let sourceWidth: Int
    let outputHeight: Int
    let outputWidth: Int
    let defectRemoval: Bool

    enum CodingKeys: String, CodingKey {
        case mode
        case engineRequested = "engine_requested"
        case engineUsed = "engine_used"
        case conditionSafe = "condition_safe"
        case rectified
        case upscale
        case sourceHeight = "source_height"
        case sourceWidth = "source_width"
        case outputHeight = "output_height"
        case outputWidth = "output_width"
        case defectRemoval = "defect_removal"
    }
}

struct EnhancementOutput: Sendable {
    let imageData: Data
    let metadata: EnhancementMetadata?
}
