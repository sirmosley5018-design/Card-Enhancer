import PhotosUI
import SwiftUI
import UIKit

struct EnhanceView: View {
    @Environment(AppSettings.self) private var settings

    @State private var selectedPhoto: PhotosPickerItem?
    @State private var sourceImage: UIImage?
    @State private var outputImage: UIImage?
    @State private var outputData: Data?
    @State private var outputURL: URL?
    @State private var metadata: EnhancementMetadata?
    @State private var request = EnhancementRequest()
    @State private var isCameraPresented = false
    @State private var isEnhancing = false
    @State private var errorMessage: String?

    var body: some View {
        ScrollView {
            VStack(spacing: 20) {
                imageStage
                captureControls

                if sourceImage != nil {
                    settingsCard
                    enhanceButton
                }

                if let metadata {
                    metadataCard(metadata)
                }
            }
            .padding()
        }
        .navigationTitle("Card Enhancer")
        .sheet(isPresented: $isCameraPresented) {
            CameraPicker { image in
                sourceImage = image
                outputImage = nil
                outputData = nil
                outputURL = nil
                metadata = nil
            }
            .ignoresSafeArea()
        }
        .onChange(of: selectedPhoto) { _, newValue in
            guard let newValue else { return }
            Task {
                if let data = try? await newValue.loadTransferable(type: Data.self),
                   let image = UIImage(data: data) {
                    await MainActor.run {
                        sourceImage = image
                        outputImage = nil
                        outputData = nil
                        outputURL = nil
                        metadata = nil
                    }
                }
            }
        }
        .alert("Enhancement Error", isPresented: Binding(
            get: { errorMessage != nil },
            set: { if !$0 { errorMessage = nil } }
        )) {
            Button("OK", role: .cancel) {}
        } message: {
            Text(errorMessage ?? "Unknown error")
        }
    }

    @ViewBuilder
    private var imageStage: some View {
        Group {
            if let sourceImage, let outputImage {
                BeforeAfterView(before: sourceImage, after: outputImage)
                    .frame(height: 460)
            } else if let sourceImage {
                Image(uiImage: sourceImage)
                    .resizable()
                    .scaledToFit()
                    .frame(maxWidth: .infinity)
                    .frame(height: 460)
                    .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
            } else {
                ContentUnavailableView(
                    "Add a Card",
                    systemImage: "rectangle.portrait.on.rectangle.portrait",
                    description: Text("Capture a card or choose a scanner/photo image.")
                )
                .frame(height: 360)
            }
        }
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
    }

    private var captureControls: some View {
        HStack(spacing: 12) {
            Button {
                isCameraPresented = true
            } label: {
                Label("Camera", systemImage: "camera.fill")
                    .frame(maxWidth: .infinity)
            }
            .buttonStyle(.borderedProminent)

            PhotosPicker(selection: $selectedPhoto, matching: .images) {
                Label("Library", systemImage: "photo.on.rectangle")
                    .frame(maxWidth: .infinity)
            }
            .buttonStyle(.bordered)
        }
    }

    private var settingsCard: some View {
        VStack(alignment: .leading, spacing: 16) {
            Picker("Mode", selection: $request.mode) {
                ForEach(EnhancementMode.allCases) { mode in
                    Text(mode.title).tag(mode)
                }
            }
            .pickerStyle(.segmented)

            Text(request.mode.explanation)
                .font(.footnote)
                .foregroundStyle(request.mode == .listing ? .secondary : .orange)

            Toggle("Auto crop + perspective", isOn: $request.autoRectify)

            Picker("Upscale", selection: $request.upscale) {
                Text("1×").tag(1)
                Text("2×").tag(2)
                Text("4×").tag(4)
            }
            .pickerStyle(.segmented)

            if request.mode == .restorationPreview {
                Picker("Restoration engine", selection: $request.engine) {
                    ForEach(EnhancementEngine.allCases) { engine in
                        Text(engine.title).tag(engine)
                    }
                }
            } else {
                Label("Deterministic local engine", systemImage: "checkmark.shield.fill")
                    .font(.subheadline.weight(.semibold))
            }
        }
        .padding()
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
    }

    private var enhanceButton: some View {
        VStack(spacing: 10) {
            Button {
                Task { await enhance() }
            } label: {
                HStack {
                    if isEnhancing { ProgressView() }
                    Text(isEnhancing ? "Enhancing…" : "Enhance Card")
                }
                .frame(maxWidth: .infinity)
            }
            .buttonStyle(.borderedProminent)
            .controlSize(.large)
            .disabled(isEnhancing)

            if let outputURL {
                ShareLink(
                    item: outputURL,
                    preview: SharePreview("Enhanced sports card")
                ) {
                    Label("Share Enhanced PNG", systemImage: "square.and.arrow.up")
                }
            }
        }
    }

    private func metadataCard(_ metadata: EnhancementMetadata) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Label(
                metadata.conditionSafe ? "Condition-safe listing output" : "Restoration preview",
                systemImage: metadata.conditionSafe ? "checkmark.shield.fill" : "wand.and.stars"
            )
            .font(.headline)

            Text("Engine: \(metadata.engineUsed)")
            Text("Rectified: \(metadata.rectified ? "Yes" : "No")")
            Text("Output: \(metadata.outputWidth) × \(metadata.outputHeight)")
            Text("Defect removal: \(metadata.defectRemoval ? "Enabled" : "Off")")
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding()
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
    }

    @MainActor
    private func enhance() async {
        guard let sourceImage,
              let jpeg = sourceImage.jpegData(compressionQuality: 0.96),
              let baseURL = settings.baseURL else {
            errorMessage = EnhancementAPIError.invalidBaseURL.localizedDescription
            return
        }

        isEnhancing = true
        defer { isEnhancing = false }

        do {
            var effectiveRequest = request
            if effectiveRequest.mode == .listing {
                effectiveRequest.engine = .local
            }
            let result = try await EnhancementAPI(baseURL: baseURL).enhance(
                jpegData: jpeg,
                request: effectiveRequest
            )
            guard let image = UIImage(data: result.imageData) else {
                throw EnhancementAPIError.invalidResponse
            }
            outputData = result.imageData
            let shareURL = FileManager.default.temporaryDirectory
                .appendingPathComponent("enhanced-card-\(UUID().uuidString).png")
            try result.imageData.write(to: shareURL, options: .atomic)
            outputURL = shareURL
            outputImage = image
            metadata = result.metadata
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
