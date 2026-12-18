"""Compile/run pure Java tests with an installed JDK; no Android/device tools."""
import argparse
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java-home', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True, help='New host-test directory')
    a = p.parse_args()
    source = Path(__file__).resolve().parents[1] / 'src/com/xplosivoctopus/s22diagnostics/IdentityCheck.java'
    assert source.is_file(), 'missing required pure Java IdentityCheck implementation'
    a.output.mkdir(parents=True, exist_ok=False)
    ext = '.exe' if __import__('os').name == 'nt' else ''
    subprocess.run([str(a.java_home/'bin'/('javac'+ext)), '--release', '8', '-Xlint:-options', '-d', str(a.output), str(source), str(source.with_name('SelinuxStatus.java')), str(Path(__file__).with_name('IdentityCheckTest.java'))], check=True)
    subprocess.run([str(a.java_home/'bin'/('java'+ext)), '-cp', str(a.output), 'com.xplosivoctopus.s22diagnostics.IdentityCheckTest'], check=True)


if __name__ == '__main__':
    main()
