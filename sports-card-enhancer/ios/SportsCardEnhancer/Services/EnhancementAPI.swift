import Foundation

enum EnhancementAPIError: LocalizedError {
    case invalidBaseURL
    case invalidResponse
    case server(status: Int, message: String)

    var errorDescription: String? {
        switch self {
        case .invalidBaseURL:
            "Set a valid API URL in Settings."
        case .invalidResponse:
            "The enhancement service returned an invalid response."
        case let .server(status, message):
            "Enhancement failed (HTTP \(status)): \(message)"
        }
    }
}

struct EnhancementAPI: Sendable {
    let baseURL: URL
    var session: URLSession = .shared

    func enhance(jpegData: Data, request: EnhancementRequest) async throws -> EnhancementOutput {
        let endpoint = baseURL.appending(path: "v1/mobile/enhance")
        let boundary = "Boundary-\(UUID().uuidString)"
        var urlRequest = URLRequest(url: endpoint)
        urlRequest.httpMethod = "POST"
        urlRequest.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        urlRequest.setValue("image/png", forHTTPHeaderField: "Accept")
        urlRequest.httpBody = MultipartFormData(boundary: boundary)
            .field("mode", request.mode.rawValue)
            .field("engine", request.engine.rawValue)
            .field("auto_rectify", request.autoRectify ? "true" : "false")
            .field("upscale", String(request.upscale))
            .field("sharpen", String(request.sharpen))
            .field("denoise", String(request.denoise))
            .file("file", filename: "card.jpg", mimeType: "image/jpeg", data: jpegData)
            .finalize()

        let (data, response) = try await session.data(for: urlRequest)
        guard let http = response as? HTTPURLResponse else {
            throw EnhancementAPIError.invalidResponse
        }
        guard 200 ..< 300 ~= http.statusCode else {
            let message = String(data: data, encoding: .utf8) ?? "Unknown server error"
            throw EnhancementAPIError.server(status: http.statusCode, message: message)
        }

        let metadata: EnhancementMetadata?
        if let raw = http.value(forHTTPHeaderField: "X-Card-Metadata"),
           let jsonData = raw.data(using: .utf8) {
            metadata = try? JSONDecoder().decode(EnhancementMetadata.self, from: jsonData)
        } else {
            metadata = nil
        }

        return EnhancementOutput(imageData: data, metadata: metadata)
    }
}

private struct MultipartFormData {
    let boundary: String
    private var data = Data()

    init(boundary: String) {
        self.boundary = boundary
    }

    func field(_ name: String, _ value: String) -> Self {
        var copy = self
        copy.data.append("--\(boundary)\r\n")
        copy.data.append("Content-Disposition: form-data; name=\"\(name)\"\r\n\r\n")
        copy.data.append("\(value)\r\n")
        return copy
    }

    func file(_ name: String, filename: String, mimeType: String, data fileData: Data) -> Self {
        var copy = self
        copy.data.append("--\(boundary)\r\n")
        copy.data.append("Content-Disposition: form-data; name=\"\(name)\"; filename=\"\(filename)\"\r\n")
        copy.data.append("Content-Type: \(mimeType)\r\n\r\n")
        copy.data.append(fileData)
        copy.data.append("\r\n")
        return copy
    }

    func finalize() -> Data {
        var copy = data
        copy.append("--\(boundary)--\r\n")
        return copy
    }
}

private extension Data {
    mutating func append(_ string: String) {
        append(Data(string.utf8))
    }
}
