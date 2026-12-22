# Optimizing EDS Accuracy

**Vertical Cloud Lab (VCL) standard operating procedure**

**Author:** Ronnie Guymon · **Principal investigator:** Sterling Baird · **Project:** CALIBER<br>
**Revision:** 2, 22 DEC 2026. Revision 1 (06 NOV 2026) was written for PHSCS 588.

## Purpose of the procedure

This procedure instructs how to collect EDX data for the purpose of optimizing electron beam parameters to minimize compositional error of AlSi10Mg. It incorporates a standard EDX startup procedure while using Bayesian optimization through a Python script to process the EDX data for new parameter sets to run.

This SOP is for someone who has already been shown the entire process but may not remember the exact steps. For help with things it doesn't cover, such as the exact location of the Faraday cup or how to insert the EDX detector, ask Mike, Paul or Felipe in the microscopy lab.

## Keywords

Energy-dispersive X-ray spectroscopy (EDS), Bayesian optimization (BO), aluminum alloy

## Safety measures / precautions / equipment / PPE

- Wear gloves when handling the sample.
- SEM (BYU's Apreo)
- EDX detector (EDAX, run from TEAM)
- Faraday cup on the sample holder (the hole marked FC)
- Polished sample

## Prerequisites

- Basic SEM training
- EDS training
- Polished alloy sample, prepared with the [VCL polishing SOP](https://github.com/vertical-cloud-lab/byu-vcl/blob/c6a3050/SOP/sem-eds-polishing-sop.md). Write down its final polishing step; it goes with every dataset.
- Have TEAM installed on computer
- Know how to use DTSA-II
- Have .msa files to use as standards in DTSA-II: Al, Si and MgO, taken at the same beam voltage as the experiment and at 7.68 µs amp time, each with its Faraday-cup current in the file (`#PROBECUR`). Sets at 5, 10, 15, 20 and 25 kV are posted in [caliber#12](https://github.com/vertical-cloud-lab/caliber/issues/12).

## Reference documents

- Startup procedure document
- EDX document
- [VCL polishing SOP](https://github.com/vertical-cloud-lab/byu-vcl/blob/c6a3050/SOP/sem-eds-polishing-sop.md) ([byu-vcl PR 258](https://github.com/vertical-cloud-lab/byu-vcl/pull/258))

## Procedure

1. Follow the initial setup routine from the startup procedure document to load the sample into the chamber. Make sure to wear gloves when handling the sample, and load it with the tweezers next to the microscope.
2. Insert the EDS detector into the chamber.
3. Initialize the Python script. This will take a moment to load as models train on previous data and propose the next experiments to test.
4. Open TEAM software and log in.
5. Open the project with "Sterling Baird" in the title.
6. The script will list the three parameters to test (voltage, current, X-ray count). Set the voltage and current on the microscope and verify you have entered the parameters by typing "y" and pressing Enter in the Python script.
7. Navigate to the Faraday cup (the tiny hole with FC by it), then focus so that the hole is the only thing being viewed. Wait until the specimen current displayed in the bottom left corner stops changing, then record it to use in DTSA-II. Also type it into TEAM's probe current field, so that it is saved in the .msa file. **Don't skip this step:** spectra without a Faraday-cup current can't be quantified against standards and have to be collected again.
8. Navigate to the area of interest. Choose an area that looks flat and scratch-free in the SE image, away from pores, with nothing charging in it.
9. Adjust focus.
10. Link Z to FWD, move to the height at which the EDX detector is collimated (i.e., 10 mm on BYU's Apreo), then focus again.
11. Link Z to FWD again, move to the height at which the EDX detector is collimated (i.e., 10 mm on BYU's Apreo), then adjust focus and astigmatism.

    > **Caveat:** The quality of the microscope focus can affect the accuracy of EDX. This especially is important if the sample is not homogeneous. A defocused lens could spread the interaction volume into parts of the sample that we don't want to include in the analysis.

    > **Carbon contamination:** Carbon builds up wherever the beam dwells, and it absorbs the low-energy Mg, Al and Si X-rays. Do the high-magnification focusing on a spot next to the area of interest, then move onto the area and go through steps 12–16 without delay. If a dark rectangle appears within seconds, even at low current, stop and tell the facility staff; the chamber may need cleaning.

12. Pause the CCD camera.
13. In TEAM, check that the voltage matches the microscope's data bar, the working distance reads about 10 mm, and the amp time is 7.68 µs.
14. Record the X-ray input count rate (ICPS) of the EDX detector in the lower left-hand corner of TEAM. Enter this information, as well as the percent dead time found next to the count rate, into the script. The script will give you the live time limit.
15. Type "y" once you have the live time. The script then asks whether to run this trial or abandon it:
    - To run it, type "R". Then click the "Advanced Properties" tab on the right side of the screen, change "Limit" to being limited by live time and enter the live time given by the script.
    - If the settings don't work, for example because the live time would be too long, type "A" and then the reason. The script records the trial as abandoned. Skip to step 19.
16. Run EDX collection for the live time under the parameter conditions recorded. While the X-rays are being collected, record the ICPS, percent dead time and live time in a GitHub issue.
17. Save files with the experiment number to the project's folder on Box: the .msa file, and an SEM image (TIFF) of the area. The TIFF's metadata records the voltage and current set on the microscope.
18. Check each new .msa file. Open it in a text editor and confirm:
    - `#BEAMKV` is the voltage you set. Compare it with the microscope's data bar or the TIFF. As a second check, the background of the spectrum should end at the beam voltage (e.g., at 5 keV for a 5 kV beam).
    - `#PROBECUR` is there and equals the Faraday-cup current from step 7.
    - `##AmpTime (usec)` is 7.68, and `##TakeOff Angle` is about 35 (TEAM calculates it from the working distance).

    If a value is wrong, keep the original file, edit a copy (e.g., `exp12_corrected.msa`) to the value actually used, and note what you changed and why. You can check the files by hand, or post them in a GitHub comment and ask `@claude` to check them.

19. Repeat steps 6–18 for the next two parameter sets.
20. Process the .msa file for each experiment from the SEM computer in DTSA-II using standards-based quantification analysis. Use standards taken at the same voltage as the experiment. If a standard is an oxide, make sure its composition is entered as the oxide, not a pure element. For example, enter the Mg standard's composition as MgO, not pure Mg.
21. After DTSA-II processes the data and outputs a guessed composition of the sample for each experiment, enter this data (elemental composition and any other data relevant to the project) into the script. The model will retrain and suggest new experiments.
22. Run experiments until EDX results match those of the control comparison.
23. At the end of the session, read the Faraday cup again and record it, to check that the current didn't drift. Retract the EDX detector, then unload the specimen, pump the SEM chamber, and put the specimen under vacuum if necessary.
