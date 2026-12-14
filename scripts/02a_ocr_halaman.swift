import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
let dir = args[1]
// argumen kedua "koreksi" menyalakan koreksi bahasa
let koreksiBahasa = args.count > 2 && args[2] == "koreksi"
let files = try! FileManager.default.contentsOfDirectory(atPath: dir).filter { $0.hasSuffix(".png") }.sorted()
for f in files {
    let url = URL(fileURLWithPath: dir + "/" + f)
    guard let img = NSImage(contentsOf: url), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = koreksiBahasa
    req.recognitionLanguages = ["id-ID", "en-US"]
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try! handler.perform([req])
    var items: [(Double, Double, String)] = []
    for o in req.results ?? [] {
        if let t = o.topCandidates(1).first {
            items.append((Double(o.boundingBox.midY), Double(o.boundingBox.minX), t.string))
        }
    }
    // urut dari atas ke bawah, lalu kiri ke kanan
    items.sort { a, b in
        if abs(a.0 - b.0) > 0.006 { return a.0 > b.0 }
        return a.1 < b.1
    }
    var lines: [String] = []
    var lastY = -1.0
    for it in items {
        if lastY >= 0 && abs(it.0 - lastY) <= 0.006 && !lines.isEmpty {
            lines[lines.count - 1] += " " + it.2
        } else {
            lines.append(it.2)
        }
        lastY = it.0
    }
    let text = lines.joined(separator: "\n")
    try! text.write(toFile: dir + "/" + f.replacingOccurrences(of: ".png", with: ".txt"), atomically: true, encoding: .utf8)
    print("done", f, lines.count)
}
