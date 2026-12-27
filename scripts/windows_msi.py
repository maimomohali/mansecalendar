"""Package a staged PyInstaller directory using standard Windows Installer actions."""

import ctypes
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import uuid

import msilib as m
from msilib import add_data, schema

NAME = "모모의 만세력"
APP = "MomoManseCalendar"
UPGRADE = uuid.UUID("722bb400-5919-4229-b12f-0076d269cc87")
REGISTRY = r"Software\MomoManseCalendar\Components"


def _guid(label):
    return "{" + str(uuid.uuid5(UPGRADE, label)).upper() + "}"


def _korean_database(path):
    # msilib has no Database.Import wrapper. Import _ForceCodepage while
    # every existing string is ASCII so there is no lossy transcoding.
    api = ctypes.WinDLL("msi")
    handle = ctypes.c_uint()
    api.MsiOpenDatabaseW.argtypes = (ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint))
    api.MsiDatabaseImportW.argtypes = (ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p)

    def check(code):
        if code:
            raise ctypes.WinError(code)

    check(api.MsiOpenDatabaseW(str(path), m.MSIDBOPEN_TRANSACT, ctypes.byref(handle)))
    try:
        with TemporaryDirectory(dir=path.parent) as folder:
            table = Path(folder) / "_ForceCodepage.idt"
            table.write_bytes(b"\r\n\r\n949\t_ForceCodepage\r\n")
            check(api.MsiDatabaseImportW(handle, folder, table.name))
            check(api.MsiDatabaseCommit(handle))
    finally:
        api.MsiCloseHandle(handle)


def _metadata(db, icon, version):
    summary = db.GetSummaryInformation(3)
    summary.SetProperty(m.PID_TEMPLATE, "x64;1042")
    summary.SetProperty(m.PID_PAGECOUNT, 500)
    summary.SetProperty(m.PID_WORDCOUNT, 10)  # compressed + no elevation
    summary.Persist()
    for key, value in (("ProductLanguage", "1042"), ("ProductName", NAME)):
        view = db.OpenView("UPDATE `Property` SET `Value` = ? WHERE `Property` = ?")
        row = m.CreateRecord(2)
        row.SetString(1, value)
        row.SetString(2, key)
        view.Execute(row)
        view.Close()

    upgrade_code = "{" + str(UPGRADE).upper() + "}"
    add_data(db, "Icon", [("Momo.ico", m.Binary(str(icon)))])
    add_data(db, "Property", [
        ("UpgradeCode", upgrade_code),
        ("SecureCustomProperties", "OLDPRODUCTS;NEWERPRODUCTS"),
        ("ARPPRODUCTICON", "Momo.ico"),
        ("ARPNOMODIFY", "1"), ("ARPNOREPAIR", "1"),
        ("DefaultUIFont", "Body"),
    ])
    # The previous version is removed inside the rollback transaction.
    # OnlyDetect (2) keeps newer versions out of the removal set.
    add_data(db, "Upgrade", [
        (upgrade_code, None, version, None, 0, None, "OLDPRODUCTS"),
        (upgrade_code, version, None, None, 2, None, "NEWERPRODUCTS"),
    ])
    add_data(db, "LaunchCondition", [
        ("Installed OR NOT NEWERPRODUCTS", "이미 더 높은 버전이 설치되어 있습니다."),
        ("Installed OR (VersionNT64 AND NOT ALLUSERS)", "64비트 Windows의 현재 사용자용 설치 파일입니다."),
    ])


def _payload(db, app):
    add_data(db, "Directory", [
        ("TARGETDIR", None, "SourceDir"),
        ("LocalAppDataFolder", "TARGETDIR", "."),
        ("UserPrograms", "LocalAppDataFolder", "Programs"),
        ("APPDIR", "UserPrograms", "MOMOMA01|" + APP),
        ("ProgramMenuFolder", "TARGETDIR", "."),
        ("DesktopFolder", "TARGETDIR", "."),
    ])
    add_data(db, "Feature", [("Main", None, NAME, None, 0, 1, "APPDIR", 0)])
    cab = m.CAB("momo.cab")
    files = []

    def add_folder(folder, directory):
        # One HKCU key path per directory component (64-bit | RegistryKeyPath).
        component = "C" + directory
        marker = "R" + directory
        relative = folder.relative_to(app).as_posix().lower()
        code = _guid("directory/" + relative)
        add_data(db, "Registry", [(marker, 1, REGISTRY, code, "[ProductVersion]", component)])
        add_data(db, "Component", [(component, code, directory, 256 | 4, None, marker)])
        add_data(db, "FeatureComponents", [("Main", component)])
        # A null FileName only removes the directory if it is empty.
        add_data(db, "RemoveFile", [("Empty" + directory, component, None, directory, 2)])
        for n, file in enumerate(sorted(folder.iterdir()), 1):
            if (file.is_symlink() or file.is_junction() or file.name.lower() == "local_data"
                    or file.name.lower().endswith((".db", ".sqlite", ".sqlite3", ".bak", ".key",
                                                   "-shm", "-wal", "-journal", "api_key.txt"))):
                raise ValueError("Unsafe installer input")
            name = f"MC{n:06d}|{file.name}"
            if file.is_dir():
                child = "D" + uuid.uuid5(UPGRADE, relative + "/" + file.name.lower()).hex
                add_data(db, "Directory", [(child, directory, name)])
                add_folder(file, child)
            else:
                key = "MomoExe" if file == app / (APP + ".exe") else f"F{len(files)}"
                seq, _ = cab.append(str(file), file.name, key)
                files.append((key, component, name, file.stat().st_size, None, None, 512, seq))

    add_folder(app, "APPDIR")
    add_data(db, "File", files)
    # Non-advertised links inherit the EXE's embedded multiresolution icon.
    add_data(db, "Shortcut", [
        (key, target, "MOMO|" + NAME, "CAPPDIR", "[#MomoExe]", None,
         NAME, None, None, None, 1, "APPDIR")
        for key, target in (("Desktop", "DesktopFolder"), ("Start", "ProgramMenuFolder"))
    ])
    cab.commit(db)
    return len(files)


def _dialogs(db):
    add_data(db, "TextStyle", [
        ("Body", "Malgun Gothic", 9, None, 0),
        ("Heading", "Malgun Gothic", 13, None, 1),
    ])
    title = "[ProductName] [ProductVersion]"
    keep = "새 명식은 현재 Windows 계정으로 암호화합니다. 앱 제거 후에도 기록이 남습니다. 기존 평문 기록은 앱에서 직접 변환하세요."

    def prompt(dialog, height, label):
        box = m.Dialog(db, dialog, 50, 50, 360, height, 3, title, "Cancel", "Cancel", "Cancel")
        box.line("Line", 0, height - 41, 360, 1)
        box.pushbutton("Cancel", 279, height - 30, 65, 19, 3, "취소", "Continue").event("EndDialog", "Exit")
        button = box.pushbutton("Continue", 175, height - 30, 96, 19, 3, label, "Cancel")
        if dialog == "UninstallDlg":
            button.event("[REMOVE]", "ALL", ordering=1)
        button.event("EndDialog", "Return", ordering=2)
        return box

    setup = prompt("SetupDlg", 228, "동의하고 설치")
    setup.text("Heading", 16, 12, 328, 22, 3, "{\\Heading}모모의 만세력 설치")
    setup.text("Info", 16, 43, 328, 31, 3,
               "현재 사용자 계정에 앱을 설치하고 바탕 화면과 시작 메뉴에 바로 가기를 만듭니다.")
    setup.text("Records", 16, 77, 328, 33, 3, keep)
    setup.text("License", 16, 113, 328, 70, 3,
               "Microsoft 구성 요소의 저작권 고지를 유지하세요. 상표로 제휴 관계를 암시하거나 "
               "다른 운영체제에서 사용하거나 악성·기만·불법 목적으로 이용할 수 없습니다. 재배포 시 동등한 "
               "보호 조건을 적용하세요. 자세한 내용은 설치 폴더의 licenses\\Python-LICENSE.txt에 있습니다.")

    remove = prompt("UninstallDlg", 128, "앱 제거")
    remove.text("Heading", 16, 12, 328, 22, 3, "{\\Heading}모모의 만세력을 제거할까요?")
    remove.text("Records", 16, 44, 328, 38, 3, keep)

    progress = m.Dialog(db, "ProgressDlg", 50, 50, 360, 94, 1, title, "Status", None, None)
    progress.text("Status", 16, 14, 328, 27, 3, "Windows에서 작업을 진행하고 있습니다.")
    bar = progress.control("Bar", "ProgressBar", 16, 50, 328, 11, 1, None, None, None, None)
    bar.mapping("SetProgress", "Progress")

    for dialog, message in (
        ("DoneDlg", "설치를 마쳤습니다. 바탕 화면의 모모의 만세력 아이콘을 두 번 눌러 실행하세요."),
        ("FailedDlg", "작업을 마치지 못했습니다. 설치 파일과 사용 권한을 확인하세요."),
    ):
        box = m.Dialog(db, dialog, 50, 50, 360, 109, 3, title, "Finish", "Finish", "Finish")
        installed = box.text("Message", 16, 17, 328, 45, 3, message)
        if dialog == "DoneDlg":
            # MSI permits one dialog for each negative exit sequence.
            installed.condition("Hide", "Installed")
            removed = box.text("Removed", 16, 17, 328, 45, 2, "앱을 제거했습니다. " + keep)
            removed.condition("Show", "Installed")
        box.pushbutton("Finish", 279, 74, 65, 19, 3, "닫기", "Finish").event("EndDialog", "Return")


def _sequences(db):
    # FindRelatedProducts precedes LaunchConditions even for silent installs.
    checks = [
        ("FindRelatedProducts", None, 100),
        ("LaunchConditions", None, 200),
        ("CostInitialize", None, 800),
        ("FileCost", None, 900),
        ("CostFinalize", None, 1000),
    ]
    add_data(db, "InstallUISequence", checks + [
        ("SetupDlg", "NOT Installed", 500),
        ("UninstallDlg", "Installed", 510),
        ("ProgressDlg", None, 1100),
        ("ExecuteAction", None, 1300),
        ("DoneDlg", None, -1),
        ("FailedDlg", None, -3),
    ])
    add_data(db, "InstallExecuteSequence", checks + [
        ("InstallValidate", None, 1400),
        ("InstallInitialize", None, 1500),
        ("RemoveExistingProducts", "OLDPRODUCTS", 1550),
        ("ProcessComponents", None, 1600),
        ("UnpublishFeatures", None, 1800),
        ("RemoveRegistryValues", None, 2600),
        ("RemoveShortcuts", None, 3200),
        ("RemoveFiles", None, 3500),
        ("RemoveFolders", None, 3600),
        ("InstallFiles", None, 4000),
        ("CreateShortcuts", None, 4500),
        ("WriteRegistryValues", None, 5000),
        ("RegisterUser", None, 6000),
        ("RegisterProduct", None, 6100),
        ("PublishFeatures", None, 6300),
        ("PublishProduct", None, 6400),
        ("InstallFinalize", None, 6600),
    ])


def _validate(path, count, version):
    """Read the serialized database, including Korean strings and CAB stream."""
    db = m.OpenDatabase(str(path), m.MSIDBOPEN_READONLY)

    def rows(sql):
        view = db.OpenView(sql)
        try:
            view.Execute(None)
            result = []
            while record := view.Fetch():
                result.append(tuple(record.GetString(i + 1) for i in range(record.GetFieldCount())))
            return result
        finally:
            view.Close()

    try:
        summary = db.GetSummaryInformation(0)
        props = dict(rows("SELECT * FROM `Property`"))
        links = rows("SELECT `Directory_`, `Name`, `Target` FROM `Shortcut`")
        ui = rows("SELECT `Sequence` FROM `InstallUISequence`")
        if not (
            len(ui) == len(set(ui))
            and summary.GetProperty(m.PID_TEMPLATE) in ("x64;1042", b"x64;1042")
            and summary.GetProperty(m.PID_WORDCOUNT) == 10
            and props.get("ProductName") == NAME
            and props.get("ProductVersion") == version
            and props.get("ProductLanguage") == "1042"
            and "ALLUSERS" not in props
            and len(rows("SELECT `UpgradeCode` FROM `Upgrade`")) == 2
            and rows("SELECT `Name` FROM `Icon`") == [("Momo.ico",)]
            and rows("SELECT `File` FROM `File` WHERE `File` = 'MomoExe'") == [("MomoExe",)]
            and set(links) == {(location, "MOMO|" + NAME, "[#MomoExe]")
                               for location in ("ProgramMenuFolder", "DesktopFolder")}
            and len(rows("SELECT `File` FROM `File`")) == count
            and rows("SELECT `Cabinet` FROM `Media`") == [("#momo.cab",)]
            and ("momo.cab",) in rows("SELECT `Name` FROM `_Streams`")
            and not rows("SELECT `Action` FROM `CustomAction`")
            and not rows("SELECT `FileName` FROM `RemoveFile` WHERE `FileName` IS NOT NULL")
        ):
            raise ValueError("Invalid MSI package")
    finally:
        db.Close()


def build(msi, app, icon, version):
    """Create a single self-contained Korean MSI in a fresh staging area."""
    msi, app, icon = Path(msi).absolute(), Path(app).absolute(), Path(icon).absolute()
    if not m.AMD64 or not re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,5}", version):
        raise ValueError("Expected Windows x64 and a numeric three-part version")
    if any(int(v) > limit for v, limit in zip(version.split("."), (255, 255, 65535))):
        raise ValueError("Version is outside MSI limits")
    if msi.exists() or msi.is_relative_to(app) or app.is_symlink() or app.is_junction():
        raise ValueError("Use a fresh MSI path outside the staged application")
    if not (app / (APP + ".exe")).is_file() or not icon.is_file():
        raise ValueError("Missing executable or icon")

    m.init_database(str(msi), schema, APP, _guid("product/" + version), version, "maimomohali").Close()
    _korean_database(msi)
    db = m.OpenDatabase(str(msi), m.MSIDBOPEN_TRANSACT)
    try:
        _metadata(db, icon, version)
        _dialogs(db)
        _sequences(db)
        count = _payload(db, app)
        db.Commit()
    finally:
        db.Close()
    _validate(msi, count, version)
