import Foundation
import Vision
import CoreImage
import AppKit

guard CommandLine.arguments.count == 3 else {
    fputs("Usage: cutout_foreground.swift <input> <output.png>\n", stderr)
    exit(1)
}

let inURL = URL(fileURLWithPath: CommandLine.arguments[1])
let outURL = URL(fileURLWithPath: CommandLine.arguments[2])

guard let ciInput = CIImage(contentsOf: inURL) else {
    fputs("Failed to load input image\n", stderr)
    exit(1)
}

let request = VNGenerateForegroundInstanceMaskRequest()
let handler = VNImageRequestHandler(ciImage: ciInput, options: [:])
try handler.perform([request])

guard let result = request.results?.first else {
    fputs("No foreground mask detected\n", stderr)
    exit(1)
}

let maskBuffer = try result.generateScaledMaskForImage(forInstances: result.allInstances, from: handler)
let maskImage = CIImage(cvPixelBuffer: maskBuffer)

let clearBG = CIImage(color: .clear).cropped(to: ciInput.extent)
guard let blend = CIFilter(name: "CIBlendWithMask") else {
    fputs("Missing CIBlendWithMask\n", stderr)
    exit(1)
}
blend.setValue(ciInput, forKey: kCIInputImageKey)
blend.setValue(clearBG, forKey: kCIInputBackgroundImageKey)
blend.setValue(maskImage, forKey: kCIInputMaskImageKey)

guard let output = blend.outputImage else {
    fputs("Blend failed\n", stderr)
    exit(1)
}

let ctx = CIContext()
guard let cgImage = ctx.createCGImage(output, from: ciInput.extent) else {
    fputs("CGImage render failed\n", stderr)
    exit(1)
}

let rep = NSBitmapImageRep(cgImage: cgImage)
guard let pngData = rep.representation(using: .png, properties: [:]) else {
    fputs("PNG encode failed\n", stderr)
    exit(1)
}

try pngData.write(to: outURL)
print("✅ Foreground cutout saved: \(outURL.path) (\(cgImage.width)x\(cgImage.height))")
