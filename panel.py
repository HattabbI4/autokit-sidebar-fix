"""Install or roll back the Camry D200 CarPlay sidebar helper."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = 'd85c4b819e56e96448c184c1dc8f6d17edcdac85e224cc0c06883968b039aec8'
HOOK = b'\nexec /system/bin/sh /system/bin/camry-panel\n'
BOOT = '/system/bin/yap_firstboot'
SAVE = BOOT + '.pre-panel'
PANEL = '/system/bin/camry-panel'
PKG = 'local.camry.paneltrace'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['install', 'rollback'])
    parser.add_argument('serial', help='serial from adb devices')
    args = parser.parse_args()
    def adb(*cmd):
        return subprocess.check_output(['adb', '-s', args.serial, *cmd], stderr=subprocess.STDOUT, timeout=60)
    def shell(command):
        lines = adb('shell', '(' + command + ') && echo CAMRY_OK').decode().splitlines()
        if not lines or lines[-1] != 'CAMRY_OK':
            raise RuntimeError('\n'.join(lines))
        return '\n'.join(lines[:-1])
    def require(ok, msg):
        if not ok:
            raise RuntimeError(msg)
    def exists(path):
        return shell('if test -e '+path+'; then echo yes; else echo no; fi') == 'yes'
    require(shell('getprop ro.build.display.id') == 'D200-20181015.2220_01-S1-ru_yandex', 'Другая сборка D200')
    require('uid=0(' in shell('id'), 'Требуется root ADB')
    helper = (ROOT/'camry-panel').read_bytes()
    with tempfile.TemporaryDirectory() as stage:
        local = Path(stage)/'transfer'
        def read(path):
            adb('pull', path, str(local))
            return local.read_bytes()
        def put(path, data):
            tmp = path + '.panel-install'
            local.write_bytes(data)
            adb('push', str(local), tmp)
            shell('chown 0:2000 '+tmp+' && chmod 0755 '+tmp+' && restorecon '+tmp+' && sh -n '+tmp)
            require(read(tmp) == data, 'Ошибка сверки '+tmp)
            shell('busybox mv -f '+tmp+' '+path+' && restorecon '+path)
        current = read(BOOT)
        original = read(SAVE) if exists(SAVE) else current
        require(hashlib.sha256(original).hexdigest() == ORIGINAL, 'Неизвестный загрузочный файл')
        patched = original + HOOK
        require(current in (original, patched), 'Загрузочный файл изменён другой доработкой')
        if exists(PANEL):
            require(read(PANEL) == helper, 'Установлена другая версия camry-panel')
        if args.action == 'install':
            for line in (ROOT/'SHA256SUMS').read_text().splitlines():
                digest, name = line.split('  ',1)
                require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, 'Ошибка SHA-256: '+name)
            require(b'Success' in adb('install','-r',str(ROOT/'panel.apk')), 'Ошибка установки APK')
            require('Error' not in shell('am start -n '+PKG+'/.Arm'), 'Не удалось активировать APK')
            require(shell('run-as '+PKG+' cat /proc/sys/kernel/random/boot_id') == shell('cat /proc/sys/kernel/random/boot_id'), 'run-as недоступен')
        elif not exists(SAVE):
            print('Обработчик не установлен.')
            return
        try:
            shell('mount -o remount,rw /system')
            if args.action == 'install':
                if not exists(SAVE):
                    shell('busybox cp -p '+BOOT+' '+SAVE)
                require(read(SAVE) == original, 'Ошибка резервной копии')
                put(PANEL, helper)
                put(BOOT, patched)
            else:
                put(BOOT, original)
                require(read(BOOT) == original, 'Ошибка восстановления')
                shell('busybox rm -f '+PANEL+' '+SAVE)
            shell('sync')
        finally:
            shell('mount -o remount,ro /system')
    print('Готово. Перезагрузите магнитолу по инструкции.')

if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc) + '\n' + str(getattr(exc, 'output', b'')))
