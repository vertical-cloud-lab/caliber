# -*- coding: utf-8 -*-
# NIST DTSA-II (Jython 2.7) script: where each candidate alloy's usable beam-energy window lies (#39).
# For each alloy (nominal composition) and beam energy, using DTSA-II's analytical spectrum simulator with an
# EDAX Octane Plus model at 35 deg take-off and 1 million counts per spectrum:
#  - the line used for each element: the one with the lowest detection limit among its lines that the beam excites;
#  - counting precision (1 sigma, % of the element's value) and detection limit (3 sqrt(B) / net, in wt%), where B is
#    the counts inside the element's region in a spectrum of the same alloy without that element (continuum plus
#    the tails of neighbouring peaks);
#  - the XPP matrix correction against the lab's standard for that element (MgO for Mg, pure elements otherwise,
#    as in #12), and its spread across four mass-absorption-coefficient tables (Chantler 2005, Heinrich 1986,
#    Henke 1993, Pouchou 1991).
# Standards and unknowns come from the same physics, so this shows counting limits and model sensitivity, not bias.
# Run: ALLOY_OUT=out ./run_dtsa2.sh kv_window.py   (writes out/kv_window.csv; DTSA-II "Polaris", Java 26)
import os, codecs, math
import java.lang as jl
import gov.nist.microanalysis.EPQLibrary as epq
import gov.nist.microanalysis.EPQLibrary.Detector as epd

outDir = os.path.abspath(os.environ.get("ALLOY_OUT", "out"))
if not os.path.isdir(outDir):
    os.makedirs(outDir)
log = codecs.open(os.path.join(outDir, "kv_window.log"), "w", "utf-8")
try:
    # Nominal compositions (mass fraction): mid-range alloying elements, impurities at about half their
    # specification maximum. C90700's P, Zn, Ni and Pb are assumed values, not a specification.
    alloys = [
        ("AlSi10Mg", 2.67, {"Al": 0.89675, "Si": 0.100, "Mg": 0.00325}),
        ("4047", 2.66, {"Si": 0.120, "Fe": 0.004, "Cu": 0.0015, "Zn": 0.001, "Mn": 0.00075, "Mg": 0.0005}),
        ("6063", 2.69, {"Mg": 0.00675, "Si": 0.004, "Fe": 0.00175, "Cu": 0.0005, "Mn": 0.0005, "Cr": 0.0005, "Zn": 0.0005, "Ti": 0.0005}),
        ("C63000", 7.58, {"Al": 0.100, "Ni": 0.050, "Fe": 0.030, "Mn": 0.0015, "Si": 0.001}),
        ("C95400", 7.45, {"Al": 0.110, "Fe": 0.040, "Ni": 0.010, "Mn": 0.0025}),
        ("C90700", 8.77, {"Sn": 0.105, "P": 0.002, "Zn": 0.0025, "Ni": 0.0025, "Pb": 0.0025}),
        ("C65500", 8.53, {"Si": 0.033, "Mn": 0.009, "Zn": 0.0075, "Fe": 0.004, "Ni": 0.003}),
    ]
    balance = {"AlSi10Mg": None, "4047": "Al", "6063": "Al", "C63000": "Cu", "C95400": "Cu", "C90700": "Cu", "C65500": "Cu"}
    stdMats = {"Mg": ("MgO", 3.58)}  # every other element against the pure element, as in #12
    densities = {"Al": 2.70, "Si": 2.33, "Mg": 1.74, "Fe": 7.87, "Cu": 8.96, "Zn": 7.13, "Mn": 7.21, "Cr": 7.19, "Ti": 4.51,
                 "Ni": 8.90, "Sn": 7.31, "P": 1.82, "Pb": 11.34}
    kVs = [5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0, 22.5, 25.0]
    macs = [("Chantler2005", epq.MassAbsorptionCoefficient.Chantler2005), ("Heinrich86", epq.MassAbsorptionCoefficient.Heinrich86),
            ("Henke1993", epq.MassAbsorptionCoefficient.Henke1993), ("Pouchou1991", epq.MassAbsorptionCoefficient.Pouchou1991)]
    COUNTS = 1.0e6

    # EDAX Octane Plus on the Apreo, as modelled in #28: 4096 x 5 eV, 35 deg elevation. Area, window and
    # distance are assumptions; at a fixed number of counts they only matter through the window's low-energy transmission.
    dp = epd.DetectorProperties.getDefaultSDDProperties(epd.ElectronProbe("Apreo C"), "EDAX Octane Plus (model)", 4096)
    sp = dp.getProperties()
    sp.setDetectorPosition(jl.Math.toRadians(35.0), 0.0, 40.0e-3, 10.0e-3)
    sp.setNumericProperty(epq.SpectrumProperties.DetectorArea, 30.0)
    sp.setNumericProperty(epq.SpectrumProperties.AluminumLayer, 40.0)
    sp.setNumericProperty(epq.SpectrumProperties.DeadLayer, 0.085)
    sp.setNumericProperty(epq.SpectrumProperties.DetectorThickness, 0.45)
    sp.setWindow(epd.XRayWindowFactory.createWindow(epd.XRayWindowFactory.Moxtek_AP3_3_Model))
    calib = epd.SDDCalibration(5.0, 0.0, 128.0)
    calib.makeBaseCalibration()
    det = epd.EDSDetector.createDetector(dp, calib)

    def fsum(xs):
        # DTSA-II's scripting module replaces the built-in sum() with a spectrum sum
        s = 0.0
        for x in xs:
            s += x
        return s

    def total(spec):
        s = 0.0
        for ch in range(spec.getChannelCount()):
            s += spec.getCounts(ch)
        return s

    def roiSum(spec, lowEv, highEv):
        lo = epq.SpectrumUtils.channelForEnergy(spec, lowEv)
        hi = epq.SpectrumUtils.channelForEnergy(spec, highEv)
        t = 0.0
        for ch in range(max(lo, 0), min(hi, spec.getChannelCount() - 1) + 1):
            t += spec.getCounts(ch)
        return t

    def stdMaterial(elm):
        f, rho = stdMats.get(elm, (elm, densities[elm]))
        return material(f, rho)

    def zafWith(mac, comp, xrt, props, std):
        old = epq.AlgorithmUser.getGlobalStrategy()
        s = epq.Strategy()
        s.addAlgorithm(epq.MassAbsorptionCoefficient, mac)
        epq.AlgorithmUser.applyGlobalOverride(s)
        try:
            return epq.CorrectionAlgorithm.XPP.relativeZAF(comp, xrt, props, std)
        finally:
            epq.AlgorithmUser.applyGlobalOverride(old)

    f = codecs.open(os.path.join(outDir, "kv_window.csv"), "w", "utf-8")
    f.write("alloy,kV,element,wt_pct,line,line_keV,edge_keV,overvoltage,lod_wt_pct_1M,rel_sigma_pct_1M,zaf_default,a_default,zaf_spread_pct," + ",".join("zaf_" + n for n, m in macs) + "\n")
    for name, rho, minors in alloys:
        fr = dict(minors)
        if balance[name]:
            fr[balance[name]] = 1.0 - fsum(minors.values())
        comp = epq.Material(epq.Composition(), epq.ToSI.gPerCC(rho))
        comp.defineByWeightFraction([element(e) for e in fr.keys()], [fr[e] for e in fr.keys()])
        comp.setName(name)
        for e0 in kVs:
            props = epq.SpectrumProperties()
            props.setDetector(det)
            props.setNumericProperty(epq.SpectrumProperties.BeamEnergy, e0)
            unk = simulate(comp, det, e0, 1.0, False)
            doseUnk = COUNTS / total(unk)  # nA s that gives 1 million counts
            for el in sorted(fr.keys(), key=lambda x: element(x).getAtomicNumber()):
                elm = element(el)
                stdM = stdMaterial(el)
                # The same alloy without this element: its counts inside the element's region are the background
                # the peak has to be seen against (continuum plus the tails of neighbouring peaks).
                rest = dict((k, v) for k, v in fr.items() if k != el)
                rs = fsum(rest.values())
                woComp = epq.Material(epq.Composition(), epq.ToSI.gPerCC(rho))
                woComp.defineByWeightFraction([element(k) for k in rest.keys()], [rest[k] / rs for k in rest.keys()])
                wo = simulate(woComp, det, e0, 1.0, False)
                rois = epq.RegionOfInterestSet(det.getDetectorLineshapeModel(), 0.0001)
                rois.add(elm, epq.ToSI.keV(e0), 1.0e-4)
                best = None
                for roi in rois:
                    xrts = roi.getAllTransitions()
                    if max(epq.FromSI.keV(x.getEdgeEnergy()) for x in xrts) >= 0.98 * e0:
                        continue
                    low, high = epq.FromSI.eV(roi.lowEnergy()), epq.FromSI.eV(roi.highEnergy())
                    tot = roiSum(unk, low, high) * doseUnk
                    bkg = roiSum(wo, low, high) * doseUnk
                    net = tot - bkg
                    if net <= 0.0 or el == balance[name]:
                        continue
                    lod = 100.0 * fr[el] * 3.0 * math.sqrt(bkg) / net
                    rel = 100.0 * math.sqrt(net + 2.0 * bkg) / net
                    if best is None or lod < best[0]:
                        best = (lod, rel, xrts, roi)
                if best is None and el == balance[name]:
                    xrts = None
                    for roi in rois:
                        t = roi.getAllTransitions()
                        if max(epq.FromSI.keV(x.getEdgeEnergy()) for x in t) < 0.98 * e0:
                            if xrts is None or epq.FromSI.keV(t.getWeighiestTransition().getEnergy()) > epq.FromSI.keV(xrts.getWeighiestTransition().getEnergy()):
                                xrts = t
                    best = (float("nan"), float("nan"), xrts, None)
                if best is None or best[2] is None:
                    f.write(u"%s,%g,%s,%.4f,none,,,,,,,,,%s\n" % (name, e0, el, 100.0 * fr[el], ",".join("" for m in macs)))
                    continue
                lod, rel, xrts, roi = best
                xrt = xrts.getWeighiestTransition()
                ec = epq.FromSI.keV(xrt.getEdgeEnergy())
                zs = [zafWith(m, comp, xrt, props, stdM) for n, m in macs]
                zv = [z[3] for z in zs]
                spread = 100.0 * (max(zv) - min(zv)) / (fsum(zv) / len(zv))
                zd = epq.CorrectionAlgorithm.XPP.relativeZAF(comp, xrt, props, stdM)
                f.write(u"%s,%g,%s,%.4f,%s,%.4f,%.4f,%.3f,%.5f,%.3f,%.5f,%.5f,%.3f,%s\n" % (
                    name, e0, el, 100.0 * fr[el], xrt.getSiegbahnName().replace(",", ";"), epq.FromSI.keV(xrt.getEnergy()), ec, e0 / ec,
                    lod, rel, zd[3], zd[1], spread, ",".join("%.5f" % v for v in zv)))
            log.write(u"%s %g kV done (dose for 1M counts %.3g nA s)\n" % (name, e0, doseUnk))
            log.flush()
    f.close()
except Exception, e:
    import traceback
    log.write(u"ERROR %s\n%s\n" % (e, traceback.format_exc()))
except jl.Throwable, e:
    import traceback
    log.write(u"JAVA ERROR %s\n%s\n" % (e, traceback.format_exc()))
log.close()
jl.System.exit(0)
