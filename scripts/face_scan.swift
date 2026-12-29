import Foundation
import Vision
import AppKit

// Usage: swift face_scan.swift <image_dir>
// Prints one TSV row per image (largest face):
// filename  w  h  cx  cy  yaw  roll  pitch   (normalized bbox, yaw/roll/pitch in radians)
let args = CommandLine.arguments
guard args.count >= 2 else { fputs("usage: face_scan <image_dir>\n", stderr); exit(2) }
let dirURL = URL(fileURLWithPath: args[1], isDirectory: true)
let fm = FileManager.default
let exts: Set<String> = ["jpg", "jpeg", "png", "webp"]
guard let urls = try? fm.contentsOfDirectory(at: dirURL, includingPropertiesForKeys: nil) else {
    fputs("cannot list dir\n", stderr); exit(1)
}
let files = urls.filter { exts.contains($0.pathExtension.lowercased()) }.sorted { $0.lastPathComponent < $1.lastPathComponent }

for url in files {
    autoreleasepool {
        guard let img = NSImage(contentsOf: url),
              let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return }
        let handler = VNImageRequestHandler(cgImage: cg, options: [:])
        let req = VNDetectFaceRectanglesRequest()
        do { try handler.perform([req]) } catch { return }
        let faces = req.results ?? []
        guard !faces.isEmpty else {
            print("\(url.lastPathComponent)\tNONE")
            return
        }
        // 取画面中面积最大的脸
        let best = faces.max { a, b in
            (a.boundingBox.width * a.boundingBox.height) < (b.boundingBox.width * b.boundingBox.height)
        }!
        let b = best.boundingBox
        let cx = b.origin.x + b.width / 2.0
        let cy = b.origin.y + b.height / 2.0
        let yaw = best.yaw?.doubleValue ?? 9.99
        let roll = best.roll?.doubleValue ?? 9.99
        let pitch = best.pitch?.doubleValue ?? 9.99
        print(String(format: "%@\t%.6f\t%.6f\t%.6f\t%.6f\t%.6f\t%.6f\t%.6f",
                     url.lastPathComponent, b.width, b.height, cx, cy, yaw, roll, pitch))
    }
}
