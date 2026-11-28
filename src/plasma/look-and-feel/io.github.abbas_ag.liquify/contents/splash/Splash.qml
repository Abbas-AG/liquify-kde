/*
    Liquify splash: three glass beads bounce in turn, squashing as they
    land, over the Liquify wallpaper; the capsule below fills on a spring as
    Plasma starts. Plain QtQuick, no shaders: it costs nothing at login.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later
*/
import QtQuick

Rectangle {
    id: root
    color: "#0e0f1a"

    property int stage   // set by ksplash, 1..6

    onStageChanged: {
        if (stage === 1) {
            intro.start()
        }
    }

    Image {
        anchors.fill: parent
        source: "images/background.jpg"
        fillMode: Image.PreserveAspectCrop
        sourceSize.width: width
        sourceSize.height: height
        asynchronous: false
    }

    Item {
        id: content
        anchors.centerIn: parent
        width: 260
        height: 190
        opacity: 0
        scale: 0.92

        // the beads
        Row {
            id: beads
            anchors.horizontalCenter: parent.horizontalCenter
            y: 30
            spacing: 18
            Repeater {
                model: ["#8b9cff", "#b18cff", "#ff7ab8"]
                delegate: Item {
                    id: slot
                    required property string modelData
                    required property int index
                    width: 22
                    height: 70
                    Rectangle {
                        id: bead
                        width: 22
                        height: 22
                        radius: 11
                        y: slot.height - height
                        color: slot.modelData
                        border.color: Qt.rgba(1, 1, 1, 0.35)
                        border.width: 1
                        // glass highlight
                        Rectangle {
                            x: 5; y: 3; width: 12; height: 7; radius: 4
                            color: Qt.rgba(1, 1, 1, 0.45)
                        }
                        transform: Scale {
                            id: squash
                            origin.x: 11
                            origin.y: 22
                        }
                    }
                    SequentialAnimation {
                        running: content.opacity > 0
                        loops: Animation.Infinite
                        PauseAnimation { duration: slot.index * 140 }
                        ParallelAnimation {
                            NumberAnimation { target: bead; property: "y"; to: 4; duration: 300; easing.type: Easing.OutQuad }
                            NumberAnimation { target: squash; property: "yScale"; from: 1.12; to: 1; duration: 300; easing.type: Easing.OutQuad }
                            NumberAnimation { target: squash; property: "xScale"; from: 0.9; to: 1; duration: 300; easing.type: Easing.OutQuad }
                        }
                        NumberAnimation { target: bead; property: "y"; to: slot.height - 22; duration: 300; easing.type: Easing.InQuad }
                        // landing: squash, then spring back like jelly
                        ParallelAnimation {
                            NumberAnimation { target: squash; property: "yScale"; to: 0.72; duration: 70; easing.type: Easing.OutQuad }
                            NumberAnimation { target: squash; property: "xScale"; to: 1.28; duration: 70; easing.type: Easing.OutQuad }
                        }
                        ParallelAnimation {
                            NumberAnimation { target: squash; property: "yScale"; to: 1; duration: 420; easing.type: Easing.OutElastic; easing.amplitude: 1.0; easing.period: 0.4 }
                            NumberAnimation { target: squash; property: "xScale"; to: 1; duration: 420; easing.type: Easing.OutElastic; easing.amplitude: 1.0; easing.period: 0.4 }
                        }
                        PauseAnimation { duration: (2 - slot.index) * 140 + 220 }
                    }
                }
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 116
            text: "Liquify"
            color: Qt.rgba(1, 1, 1, 0.92)
            font.family: "Inter Display"
            font.pixelSize: 26
            font.weight: Font.DemiBold
            font.letterSpacing: 0.5
        }

        // progress capsule
        Rectangle {
            id: track
            anchors.horizontalCenter: parent.horizontalCenter
            y: 168
            width: 180
            height: 6
            radius: 3
            color: Qt.rgba(1, 1, 1, 0.14)
            Rectangle {
                height: parent.height
                radius: 3
                color: "#8b9cff"
                width: Math.max(height, parent.width * Math.min(1, Math.max(0, root.stage - 1) / 5))
                Behavior on width {
                    SpringAnimation { spring: 3.0; damping: 0.32; epsilon: 0.3 }
                }
            }
        }
    }

    ParallelAnimation {
        id: intro
        NumberAnimation { target: content; property: "opacity"; to: 1; duration: 450; easing.type: Easing.OutCubic }
        NumberAnimation { target: content; property: "scale"; to: 1; duration: 600; easing.type: Easing.OutBack }
    }
}
