// Offscreen preview of the theme's SVGs through KSvg, the renderer Plasma
// uses. Frames are drawn by FrameSvgItem; shadow tiles are laid out the way
// KWin lays out a window's shadow; "glass" frames get a blurred, darkened,
// saturated copy of the backdrop under them, like KWin's blur + contrast.
//   qml6 -platform offscreen tools/preview/preview.qml -- spec.json out.png
import QtQuick
import QtQuick.Effects
import org.kde.ksvg as KSvg

Item {
    id: root
    property var spec: ({ width: 800, height: 600, items: [] })
    width: spec.width
    height: spec.height

    function load() {
        const args = Qt.application.arguments
        const i = args.indexOf("--")
        const xhr = new XMLHttpRequest()
        xhr.open("GET", "file://" + args[i + 1], false)
        xhr.send()
        spec = JSON.parse(xhr.responseText)
        outPath = args[i + 2]
    }
    property string outPath
    Component.onCompleted: { load(); grabTimer.start() }

    Image {
        id: bg
        anchors.fill: parent
        source: root.spec.background ? "file://" + root.spec.background : ""
        fillMode: Image.PreserveAspectCrop
    }
    Rectangle { anchors.fill: parent; color: "#3a3f63"; visible: !root.spec.background; z: -1 }

    ShaderEffectSource { id: bgTex; sourceItem: bg; hideSource: false; visible: false }
    MultiEffect {
        id: frosted
        source: bgTex
        anchors.fill: parent
        blurEnabled: true; blur: 1.0; blurMax: 48
        saturation: 0.7       // ~1.7x
        brightness: -0.38     // ~0.62 intensity
        visible: false
        layer.enabled: true
    }

    Repeater {
        model: root.spec.items
        delegate: Item {
            required property var modelData
            x: modelData.x; y: modelData.y; width: modelData.w; height: modelData.h

            // KWin-style shadow tiles
            Item {
                visible: !!modelData.shadow
                anchors.fill: parent
                KSvg.Svg { id: shSvg; imagePath: modelData.shadow ? modelData.shadow.path : "" }
                property real ml: shSvg.elementSize(modelData.shadow ? modelData.shadow.prefix + "-hint-left-margin" : "x").width
                property real mr: shSvg.elementSize(modelData.shadow ? modelData.shadow.prefix + "-hint-right-margin" : "x").width
                property real mt: shSvg.elementSize(modelData.shadow ? modelData.shadow.prefix + "-hint-top-margin" : "x").height
                property real mb: shSvg.elementSize(modelData.shadow ? modelData.shadow.prefix + "-hint-bottom-margin" : "x").height
                id: sh
                function es(n) { return shSvg.elementSize(modelData.shadow.prefix + "-" + n) }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-topleft" : ""
                    x: -sh.ml; y: -sh.mt; width: sh.es("topleft").width; height: sh.es("topleft").height }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-topright" : ""
                    x: parent.width + sh.mr - width; y: -sh.mt; width: sh.es("topright").width; height: sh.es("topright").height }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-bottomleft" : ""
                    x: -sh.ml; y: parent.height + sh.mb - height; width: sh.es("bottomleft").width; height: sh.es("bottomleft").height }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-bottomright" : ""
                    x: parent.width + sh.mr - width; y: parent.height + sh.mb - height; width: sh.es("bottomright").width; height: sh.es("bottomright").height }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-top" : ""
                    x: sh.es("topleft").width - sh.ml; y: -sh.mt; width: parent.width - (sh.es("topleft").width - sh.ml) - (sh.es("topright").width - sh.mr); height: sh.es("top").height }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-bottom" : ""
                    x: sh.es("bottomleft").width - sh.ml; y: parent.height + sh.mb - height; width: parent.width - (sh.es("bottomleft").width - sh.ml) - (sh.es("bottomright").width - sh.mr); height: sh.es("bottom").height }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-left" : ""
                    x: -sh.ml; y: sh.es("topleft").height - sh.mt; width: sh.es("left").width; height: parent.height - (sh.es("topleft").height - sh.mt) - (sh.es("bottomleft").height - sh.mb) }
                KSvg.SvgItem { svg: shSvg; elementId: modelData.shadow ? modelData.shadow.prefix + "-right" : ""
                    x: parent.width + sh.mr - width; y: sh.es("topright").height - sh.mt; width: sh.es("right").width; height: parent.height - (sh.es("topright").height - sh.mt) - (sh.es("bottomright").height - sh.mb) }
            }

            // glass: the frosted backdrop, masked to the frame's mask
            Item {
                anchors.fill: parent
                visible: !!modelData.glass
                ShaderEffectSource {
                    id: under
                    anchors.fill: parent
                    sourceItem: frosted
                    sourceRect: Qt.rect(parent.parent.x, parent.parent.y, parent.width, parent.height)
                    visible: false
                }
                KSvg.FrameSvgItem {
                    id: maskItem
                    anchors.fill: parent
                    imagePath: modelData.path
                    prefix: "mask"
                    visible: false
                    layer.enabled: true
                }
                MultiEffect {
                    anchors.fill: parent
                    source: under
                    maskEnabled: true
                    maskSource: maskItem
                }
            }

            KSvg.FrameSvgItem {
                visible: modelData.type === "frame"
                anchors.fill: parent
                imagePath: modelData.path || ""
                prefix: modelData.prefix || ""
            }
            KSvg.SvgItem {
                visible: modelData.type === "svg"
                anchors.fill: parent
                svg: KSvg.Svg { imagePath: modelData.type === "svg" ? modelData.path : "" }
                elementId: modelData.element || ""
            }
            Text {
                visible: !!modelData.label
                text: modelData.label || ""
                color: "#eef0f8"
                font.pixelSize: 12
                anchors.top: parent.bottom; anchors.topMargin: 4
            }
            Image {
                visible: !!modelData.icon
                source: modelData.icon ? "file://" + modelData.icon : ""
                anchors.centerIn: parent
                width: modelData.iconSize || 24; height: width
            }
        }
    }

    Timer {
        id: grabTimer
        interval: 600
        onTriggered: root.grabToImage(r => { r.saveToFile(root.outPath); Qt.quit() })
    }
}
