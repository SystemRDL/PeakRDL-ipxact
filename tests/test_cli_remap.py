import subprocess
import sys


def write_component(path, component, year):
    states = ["boot", "debug", "normal"]
    if year == 2009:
        namespace = "http://www.spiritconsortium.org/XMLSchema/SPIRIT/1685-2009"
        attribute = "ipxact:state"
    else:
        namespace = "http://www.accellera.org/XMLSchema/IPXACT/1685-2014"
        attribute = "state"
    template = """<ipxact:component xmlns:ipxact="{namespace}">
  <ipxact:vendor>example.org</ipxact:vendor><ipxact:library>test</ipxact:library>
  <ipxact:name>{component}</ipxact:name><ipxact:version>1.0</ipxact:version>
  <ipxact:remapStates>{declarations}</ipxact:remapStates>
  <ipxact:memoryMaps><ipxact:memoryMap>
    <ipxact:name>map</ipxact:name>
    {remaps}
  </ipxact:memoryMap></ipxact:memoryMaps>
</ipxact:component>"""
    declaration = "<ipxact:remapState><ipxact:name>{}</ipxact:name></ipxact:remapState>"
    remap = """<ipxact:memoryRemap {attribute}="{state}">
      <ipxact:name>{state}</ipxact:name>
      <ipxact:addressBlock>
        <ipxact:name>{state}</ipxact:name>
        <ipxact:baseAddress>0</ipxact:baseAddress><ipxact:range>4</ipxact:range>
        <ipxact:width>32</ipxact:width>
        <ipxact:register>
          <ipxact:name>status</ipxact:name><ipxact:addressOffset>0</ipxact:addressOffset>
          <ipxact:size>32</ipxact:size>
          <ipxact:field><ipxact:name>ready</ipxact:name><ipxact:bitOffset>0</ipxact:bitOffset>
            <ipxact:bitWidth>1</ipxact:bitWidth></ipxact:field>
        </ipxact:register>
      </ipxact:addressBlock>
    </ipxact:memoryRemap>"""
    path.parent.mkdir(exist_ok=True)
    path.write_text(template.format(
        namespace=namespace, component=component,
        declarations="".join(declaration.format(state) for state in states),
        remaps="".join(remap.format(attribute=attribute, state=state) for state in states),
    ), encoding="utf-8")


def test_file_specific_remap_states(tmp_path):
    # Identical basenames should still select different states in one compilation.
    paths = ["a/ip.xml", "b/ip.xml", "c/ip.xml"]
    for name, path, year in zip(["first", "second", "third"], paths, [2009, 2014, 2014]):
        write_component(tmp_path / path, name, year)
    args = [sys.executable, "-m", "peakrdl", "dump", *paths, "top.rdl"]
    (tmp_path / "top.rdl").write_text("""
        addrmap top {
            first__map a;
            second__map b;
            third__map c;
        };
    """, encoding="utf-8")
    result = subprocess.run(args + [
        "--remap-state-for", paths[0], "normal",
        "--remap-state-for", str(tmp_path / paths[0]), "boot",
        "--remap-state", "normal",
        "--remap-state-for", paths[1], "debug",
    ], cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    assert result.returncode == 0, result.stderr
    registers = [line.split()[-1] for line in result.stdout.splitlines()]
    assert registers == ["top.a.boot.status", "top.b.debug.status", "top.c.normal.status"]
