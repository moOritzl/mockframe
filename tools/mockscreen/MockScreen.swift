import SwiftUI

@main
struct MockScreenApp: App {
    var body: some Scene {
        WindowGroup { ContentView().preferredColorScheme(.dark) }
    }
}

private let ink = Color(red: 0.16, green: 0.19, blue: 0.82)
private let inkDeep = Color(red: 0.11, green: 0.13, blue: 0.62)
private let pop = Color(red: 1.00, green: 0.84, blue: 0.30)

struct Tag: View {
    let text: String
    var body: some View {
        Text(text)
            .font(.system(size: 10, weight: .bold))
            .kerning(1.6)
            .foregroundStyle(.white.opacity(0.72))
    }
}

struct Rule: View {
    var body: some View {
        Rectangle().fill(.white.opacity(0.45)).frame(height: 1)
    }
}

struct ContentView: View {
    var body: some View {
        ZStack {
            // Only the gradient runs under the status bar and the home
            // indicator. The content stays inside the safe area, or the top
            // tags collide with the clock.
            LinearGradient(colors: [ink, inkDeep],
                           startPoint: .topLeading, endPoint: .bottomTrailing)
                .ignoresSafeArea()

            // Weighted towards the top and bottom edges on purpose: --zoom top
            // and --zoom bottom crop to exactly those bands.
            VStack(spacing: 0) {
                HStack {
                    Tag(text: "PROCEDURAL")
                    Spacer()
                    Tag(text: "NO 3D MODELS")
                }
                .padding(.top, 4)

                Spacer().frame(height: 34)

                HStack(spacing: 12) {
                    Rule()
                    Text("DEVICE MOCKUP")
                        .font(.system(size: 11, weight: .bold))
                        .kerning(2.2)
                        .foregroundStyle(.white)
                        .fixedSize()
                    Rule()
                }

                Spacer().frame(height: 22)

                Text("MOCK\nFRAME")
                    .font(.system(size: 58, weight: .black))
                    .kerning(-0.5)
                    .lineSpacing(-4)
                    .multilineTextAlignment(.center)
                    .foregroundStyle(pop)

                Spacer().frame(height: 24)

                Text("Any app screenshot, rendered into a perspective device image. Geometry generated from millimetre specs.")
                    .font(.system(size: 12, weight: .medium))
                    .kerning(0.2)
                    .lineSpacing(5)
                    .multilineTextAlignment(.center)
                    .foregroundStyle(.white.opacity(0.88))
                    .frame(width: 236)

                Spacer()

                // Breaks up the empty middle the way the reference does, and
                // the terms are real: they name what the renderer actually does.
                HStack {
                    Tag(text: "Z-BUFFER")
                    Spacer()
                    Tag(text: "FRESNEL")
                    Spacer()
                    Tag(text: "ANALYTIC NORMALS")
                }

                Spacer()

                HStack(spacing: 12) {
                    Rule()
                    Text("SOFTWARE RASTERISER")
                        .font(.system(size: 11, weight: .bold))
                        .kerning(2.2)
                        .foregroundStyle(.white)
                        .fixedSize()
                    Rule()
                }

                Spacer().frame(height: 22)

                HStack {
                    Tag(text: "OPEN SOURCE")
                    Spacer()
                    Tag(text: "MIT")
                }
                .padding(.bottom, 4)
            }
            .padding(.horizontal, 26)
            .padding(.vertical, 14)
        }
    }
}
