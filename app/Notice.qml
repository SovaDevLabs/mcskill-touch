import QtQuick 2.12
import QtSystemInfo 5.0
import QtQuick.Controls 2.5
import Lomiri.Components 1.3 as Lomiri

Lomiri.MainView {
    id: view
    ScreenSaver { screenSaverEnabled: Qt.application.state !== Qt.ApplicationActive }
    applicationName: "mcskill-touch.sovadev"
    width: units.gu(74)
    height: units.gu(42)
    backgroundColor: "#111b21"
    property var report: ({})
    property bool reading: false
    Timer {
        interval: 220
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: {
            if (view.reading) return
            view.reading = true
            var request = new XMLHttpRequest()
            request.open("GET", Qt.resolvedUrl("notice.json"))
            request.onreadystatechange = function() {
                if (request.readyState === XMLHttpRequest.DONE) {
                    try { view.report = JSON.parse(request.responseText) } catch (e) {}
                    view.reading = false
                }
            }
            request.send()
        }
    }
    Column {
        anchors.centerIn: parent
        width: Math.min(parent.width - units.gu(6), units.gu(58))
        spacing: units.gu(1.6)
        Label { text: "McSkill Touch"; color: "#f1f7f6"; font.pixelSize: units.gu(3.2); font.bold: true }
        Label { width: parent.width; text: view.report.title || "Подготовка к запуску…"; wrapMode: Text.Wrap; color: "#e6f4f1"; font.pixelSize: units.gu(2.2) }
        Label { width: parent.width; visible: text.length > 0; text: view.report.detail || ""; wrapMode: Text.Wrap; color: "#bdcdcb"; font.pixelSize: units.gu(1.8) }
        Rectangle {
            visible: !view.report.error
            width: parent.width; height: units.gu(0.55); radius: height / 2; color: "#37474a"
            Rectangle { width: parent.width * Math.min(1, Math.max(0, view.report.progress || 0)); height: parent.height; radius: parent.radius; color: "#75d9bd" }
        }
        Button { visible: !!view.report.error; text: "Закрыть"; onClicked: Qt.quit() }
    }
}
