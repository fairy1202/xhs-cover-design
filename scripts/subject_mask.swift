import Foundation
import Vision
import CoreImage
import AppKit

// 生成「前景人物」软遮罩（白色=人物，黑色=背景），尺寸与原图一致。
// 用法：swift subject_mask.swift <帧图> <输出遮罩.png>
let args = CommandLine.arguments
guard args.count >= 3 else {
    FileHandle.standardError.write("usage: subject_mask.swift <input.image> <output-mask.png>\n".data(using: .utf8)!)
    exit(2)
}
let inURL = URL(fileURLWithPath: args[1])
let outURL = URL(fileURLWithPath: args[2])
guard let ciImage = CIImage(contentsOf: inURL) else {
    FileHandle.standardError.write("cannot read input image\n".data(using: .utf8)!)
    exit(3)
}
let request = VNGenerateForegroundInstanceMaskRequest()
let handler = VNImageRequestHandler(ciImage: ciImage, options: [:])
do {
    try handler.perform([request])
    guard let observation = request.results?.first else {
        FileHandle.standardError.write("no foreground instance found\n".data(using: .utf8)!)
        exit(4)
    }
    let maskBuffer = try observation.generateScaledMaskForImage(forInstances: observation.allInstances, from: handler)
    let maskImage = CIImage(cvPixelBuffer: maskBuffer)
    let context = CIContext()
    guard let cg = context.createCGImage(maskImage, from: maskImage.extent) else {
        FileHandle.standardError.write("cannot render mask\n".data(using: .utf8)!)
        exit(5)
    }
    let rep = NSBitmapImageRep(cgImage: cg)
    guard let data = rep.representation(using: .png, properties: [:]) else { exit(6) }
    try data.write(to: outURL)
    print("instances:", observation.allInstances.count)
} catch {
    FileHandle.standardError.write("vision error: \(error)\n".data(using: .utf8)!)
    exit(7)
}
