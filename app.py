import streamlit as st
import subprocess
import os
import uuid
from vina import Vina

st.set_page_config(page_title="Docking App", layout="centered")

# -----------------------------
# Helper: run shell command
# -----------------------------
def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout


# -----------------------------
# Receptor preparation (FIXED)
# -----------------------------
def prepare_receptor(pdb_file):
    receptor_path = f"/tmp/receptor_{uuid.uuid4().hex}.pdbqt"

    cmd = [
        "obabel",
        pdb_file,
        "-O", receptor_path,
        "-xr"   # IMPORTANT: receptor preparation mode
    ]

    subprocess.run(cmd, check=True)
    return receptor_path

# -----------------------------
# Ligand preparation (SMILES → PDBQT)
# -----------------------------
def prepare_ligand(smiles):
    ligand_path = f"/tmp/ligand_{uuid.uuid4().hex}.pdbqt"

    cmd = [
        "obabel",
        "-:" + smiles,
        "-O", ligand_path,
        "--gen3d",
        "-h",
        "-p", "7.4",
        "--partialcharge", "gasteiger"
    ]

    subprocess.run(cmd, check=True)
    return ligand_path

# -----------------------------
# Docking function (FIXED VINA USAGE)
# -----------------------------
def run_docking(receptor, ligand, center, box_size, exhaustiveness):

    v = Vina(sf_name="vina")

    v.set_receptor(receptor)
    v.set_ligand_from_file(ligand)

    v.compute_vina_maps(
        center=center,
        box_size=box_size
    )

    v.dock(exhaustiveness=exhaustiveness, n_poses=5)

    out_file = f"/tmp/docked_{uuid.uuid4().hex}.pdbqt"
    v.write_poses(out_file, n_poses=5)

    return v, out_file


# -----------------------------
# UI
# -----------------------------
st.title("🔬 Protein–Ligand Docking with AutoDock Vina")

pdb_file = st.file_uploader("Upload PDB file", type=["pdb"])

smiles = st.text_input(
    "Ligand SMILES",
    value="CC(=O)OC1=CC=CC=C1C(=O)O"
)

st.subheader("Docking Box")

cx = st.number_input("Center X", value=15.0)
cy = st.number_input("Center Y", value=25.0)
cz = st.number_input("Center Z", value=10.0)

sx = st.number_input("Size X", value=22.0)
sy = st.number_input("Size Y", value=22.0)
sz = st.number_input("Size Z", value=22.0)

exhaustiveness = st.slider("Exhaustiveness", 1, 32, 8)


if st.button("Run Docking"):

    if pdb_file is None:
        st.error("Please upload a PDB file")
        st.stop()

    try:
        st.write("Preparing receptor...")
        receptor = prepare_receptor(pdb_file.name)

        st.write("Preparing ligand...")
        ligand = prepare_ligand(smiles)

        st.write("Running docking...")

        v, out_file = run_docking(
            receptor,
            ligand,
            center=[cx, cy, cz],
            box_size=[sx, sy, sz],
            exhaustiveness=exhaustiveness
        )

        st.success("Docking completed!")

        st.write("Best Score:", v.score())

        with open(out_file, "r") as f:
            st.download_button(
                "Download Docked PDBQT",
                f.read(),
                file_name="docked.pdbqt"
            )

    except Exception as e:
        st.error(str(e))
