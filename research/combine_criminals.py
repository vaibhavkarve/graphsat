"""Combine criminals_reduced.dat from all the subfolders into one.

TODO: Currently there is no guarantee that every MHGraph in the
combined list is subgraph minimal. Will need to add a check for this.

"""
from pathlib import Path

import more_itertools as mit
import typer

import graphsat.morphism as morph
from research import config
from research import dat_management as datm
from research import readable_criminals as readable

# pylint: disable=invalid-name
app = typer.Typer(add_completion=False)


@app.command()
def combine_criminals() -> None:
    """Combine all criminals into one dat file.

    Every criminals_reduced.dat must be non-empty. Otherwise nothing is written.
    """
    criminal_files: list[Path] = [config.DATA_DIR / config.CRIMINALS_DEFAULT_DAT]
    criminal_files.extend(folder / 'criminals_reduced.dat'
                          for folder in sorted(config.DATA_DIR.iterdir()) if folder.is_dir())

    criminal_list = mit.flatten(map(datm.read_nonempty_dat, criminal_files))
    criminal_list_nodup = list(morph.unique_upto_isom(criminal_list))

    with open(config.DATA_DIR / config.CRIMINALS_COMBINED, 'w') as writefile:
        writefile.write('\n'.join(map(str, criminal_list_nodup)))
        writefile.write('\n')

    with open(config.DATA_DIR / config.CRIMINALS_COMBINED_HUMAN, 'w') as writefile:
        readable.write_in_readable_form(criminal_list_nodup, writefile)
    config.print_end_message()

if __name__ == '__main__':
    app()
