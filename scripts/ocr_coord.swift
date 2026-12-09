import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: ocr_coord <inDir> <outDir>"); exit(1) }
let inDir = args[1], outDir = args[2]
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
let fm = FileManager.default
let files = (try? fm.contentsOfDirectory(atPath: inDir))?.filter { $0.hasSuffix(".png") }.sorted() ?? []
for f in files {
    guard let img = NSImage(contentsOfFile: inDir + "/" + f),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    req.recognitionLanguages = ["en-US", "zh-Hans"]
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([req])
    var items: [[String:Any]] = []
    if let obs = req.results {
        for o in obs {
            guard let t = o.topCandidates(1).first?.string else { continue }
            let b = o.boundingBox
            items.append(["text":t, "x":b.minX, "y":b.midY, "h":b.height])
        }
    }
    let json = try! JSONSerialization.data(withJSONObject: items, options: [])
    let out = outDir + "/" + (f as NSString).deletingPathExtension + ".json"
    try? json.write(to: URL(fileURLWithPath: out))
    print("\(f): \(items.count)")
}
