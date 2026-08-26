import SwiftUI
import UIKit

struct BeforeAfterView: View {
    let before: UIImage
    let after: UIImage
    @State private var fraction = 0.5

    var body: some View {
        GeometryReader { proxy in
            ZStack(alignment: .leading) {
                Image(uiImage: after)
                    .resizable()
                    .scaledToFit()
                    .frame(maxWidth: .infinity, maxHeight: .infinity)

                Image(uiImage: before)
                    .resizable()
                    .scaledToFit()
                    .frame(width: proxy.size.width, height: proxy.size.height)
                    .mask(alignment: .leading) {
                        Rectangle()
                            .frame(width: proxy.size.width * fraction)
                    }

                Rectangle()
                    .fill(.white.opacity(0.9))
                    .frame(width: 2)
                    .offset(x: proxy.size.width * fraction - 1)

                Circle()
                    .fill(.ultraThinMaterial)
                    .overlay {
                        Image(systemName: "arrow.left.and.right")
                            .font(.caption.bold())
                    }
                    .frame(width: 36, height: 36)
                    .offset(x: proxy.size.width * fraction - 18)
            }
            .contentShape(Rectangle())
            .gesture(
                DragGesture(minimumDistance: 0)
                    .onChanged { value in
                        fraction = min(max(value.location.x / max(proxy.size.width, 1), 0), 1)
                    }
            )
            .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
            .accessibilityLabel("Before and after comparison")
        }
    }
}
