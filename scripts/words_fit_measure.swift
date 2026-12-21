// Flag 533: measures words the way place.tsx lays them out, in the iPhone's own font (San Francisco), on a phone `width` points wide.
// scripts/words_fit.sh runs it. Args: items.json width build30|new (build30: how the app laid words out until build 30, for comparison). One JSON line per thing that does not fit: "off" = runs off the screen, "cut" = the app ends it in "…",
// "ends" = Ananta itself sent it ending in "…".
import Cocoa

let items = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))) as! [[String: Any]]
let W = Double(CommandLine.arguments[2])!, new = CommandLine.arguments[3] == "new"
let A = W - 32
func str(_ s: Any?) -> String? { let t = s as? String; return (t ?? "").isEmpty ? nil : t }
func wid(_ s: Any?, _ size: Double, _ wt: NSFont.Weight) -> Double {
    guard let t = str(s) else { return 0 }
    return Double((t as NSString).size(withAttributes: [.font: NSFont.systemFont(ofSize: size, weight: wt)]).width)
}
func lines(_ s: Any?, _ size: Double, _ wt: NSFont.Weight, _ room: Double) -> Int {
    guard let t = str(s) else { return 0 }
    if wid(t, size, wt) <= room + 0.5 { return 1 }
    let store = NSTextStorage(string: t, attributes: [.font: NSFont.systemFont(ofSize: size, weight: wt)])
    let lm = NSLayoutManager(), tc = NSTextContainer(size: NSSize(width: room, height: 1e6))
    tc.lineFragmentPadding = 0; lm.addTextContainer(tc); store.addLayoutManager(lm); lm.ensureLayout(for: tc)
    var n = 0, i = 0
    while i < lm.numberOfGlyphs { var r = NSRange(); lm.lineFragmentRect(forGlyphAt: i, effectiveRange: &r); i = NSMaxRange(r); n += 1 }
    return n
}
var bad = 0
func say(_ kind: String, _ it: [String: Any], _ what: String, _ text: String, _ n: Int = 0) {
    bad += 1
    print(String(data: try! JSONSerialization.data(withJSONObject: ["kind": kind, "where": it["where"]!, "what": "\(it["kind"]!) \(what)", "text": text, "lines": n], options: [.sortedKeys]), encoding: .utf8)!)
}
func fit(_ it: [String: Any], _ k: String, _ size: Double, _ wt: NSFont.Weight, _ room: Double, _ most: Int) {
    let n = lines(it[k], size, wt, room)
    // a line the server already ends in "…" is the server's choice, also when the app's own "…" falls a word earlier
    if let t = str(it[k]), t.hasSuffix("…") { say("ends", it, k, t, n) }
    else if n > most { say("cut", it, k, str(it[k])!, n) }
}
for it in items {
    switch it["kind"] as! String {
    case "head":
        let more = (it["more"] as? Bool) == true ? 44.0 : 0
        if new { fit(it, "title", 17, .semibold, A - more, 2); fit(it, "sub", 13, .medium, A - more, 2) }
        else if wid(it["title"], 17, .semibold) + (str(it["sub"]) == nil ? 0 : 8 + wid(it["sub"], 13, .medium)) + more > A + 0.5 { say("off", it, "", "\(it["title"]!) + \(str(it["sub"]) ?? "")") }
    case "row":
        var room = A - 32
        if (it["left"] as? Bool) == true { room -= 40 + 12 }
        if str(it["chip"]) != nil { room -= wid(it["chip"], 12, .semibold) + 22 + 12 }
        if (it["spark"] as? Bool) == true { room -= 64 + 12 }
        if let r = str(it["right"]) {
            let num = r.range(of: "[₹$0-9]", options: .regularExpression) != nil
            room -= max(max(wid(r, num ? 15 : 13, .semibold), wid(it["right_sub"], 13, .semibold)), (it["spark"] as? Bool) == true ? 92 : 0) + 12
        }
        if (it["chev"] as? Bool) == true { room -= 20 + 12 }
        fit(it, "title", 15, .semibold, room, new ? 2 : 1); fit(it, "sub", 13, .medium, room, new ? 3 : 1)
    case "card":
        let room = A - 32 - 52 - 14 - 34
        fit(it, "title", 17, .bold, room, 2); fit(it, "sub", 14, .regular, room, 3)
    case "box":
        let kind = it["w"] as! String, paged = (it["paged"] as? Bool) == true
        let room = (kind == "peek" ? 150 : kind == "whole" ? A : (A - 12) / 2) - (paged ? 42 : 34)
        fit(it, "label", 13, .semibold, room, 1); fit(it, "change", 13, .medium, room, 1); let slim = (it["slim"] as? Bool) == true
        fit(it, "caption", new && slim ? 13 * 0.85 : 13, .medium, room, new && !slim ? 2 : 1)
        let big = (str(it["value"]) ?? "").count > 8
        if wid(it["value"], big ? 20 : 24, .bold) > room { say("cut", it, "value", str(it["value"])!) }
    case "tile":
        let room = (A - 24) / 3 - 26
        fit(it, "label", 13, .semibold, room, new ? 2 : 1); fit(it, "value", 12, .medium, room, new ? 2 : 1)
    case "kv2":
        let room = (A - 34 - 16) / 2
        fit(it, "k", 13, .medium, room, new ? 2 : 1); fit(it, "v_sub", 12, .medium, room, new ? 2 : 1)
    case "pagetitle":
        fit(it, "title", 15, .semibold, W - 2 * 72, 1)
    default: break
    }
}
FileHandle.standardError.write("checked \(items.count), not whole \(bad) at \(Int(W)) points (\(new ? "new" : "build 30"))\n".data(using: .utf8)!)
