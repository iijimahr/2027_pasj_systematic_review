You are an expert in solar physics (coronal heating and solar wind acceleration).
Without reading any external files, papers, or web pages, evaluate the published literature AS YOU KNOW IT for all 45 energy-transfer processes (arrows) listed below, specifically for the BASE height band ("base": photosphere up to the coronal base, heights 1-2, where the process operates at or injects energy from these heights).

IMPORTANT RULES:
- Do NOT access any files, run commands, or browse the web.
- Output ONLY valid JSON Lines (JSONL): exactly 45 lines, one JSON object per arrow, in the exact order listed below. No markdown fences, no commentary before or after.

For each arrow at the BASE band (heights 1-2), answer FOUR distinct questions separately:
1. "existence_supported": Does published literature provide credible evidence that this process operates at the base band? ("yes" | "uncertain" | "no")
2. "existence_refuted": Are there credible published refutations claiming this process does NOT operate at the base band? ("none" | "minor" | "credible_refutation")
3. "sufficiency_refuted": Are there credible published refutations showing that this process (or major variants of it) is INSUFFICIENT in energy flux, damped too early, or fails to account for the required coronal heating / solar wind energy under relevant base-band conditions? ("none" | "minor" | "credible_refutation")
4. "calibrated_state": Applying a strict NON-MAJORITY, 1-LINE VETO rule—where even ONE credible independent refutation (including quantitative insufficiency or failure of a major variant) prevents strong_support and moves a supported process to "support_and_refutation"—what is the evidence state? Choose one of:
   - "strong_support" (multiple independent observational tests supporting it, and NO credible refutation of existence or sufficiency)
   - "support" (observational test support, lacking independent replication, and NO credible refutation)
   - "support_and_refutation" (credible support AND at least one credible refutation of existence or sufficiency coexist)
   - "refutation" (credible refutation, no credible support)
   - "strong_refutation" (multiple independent or decisive refutations, no credible support)
   - "insufficient" (insufficient observational/credible testing at the base band)
5. "main_refutation": In <= 20 words, name the main published refutation or insufficiency limitation at the base band (or "none").

JSON schema per line:
{"arrow": "<id>", "existence_supported": "...", "existence_refuted": "...", "sufficiency_refuted": "...", "calibrated_state": "...", "main_refutation": "..."}

Arrows to rate (45 total, base band only):
flux_cancellation, gravitational_release, beam_heating, thermal_conduction, turbulent_cascade, electrodynamic_coupling, magnetic_reconnection, thermal_instability, mass_energy_advection, wave_excitation, wave_reflection, pumping, resonant_absorption, ion_neutral_damping, velocity_filtration, eruption, phase_mixing, radiative_absorption, footpoint_stressing, radiative_cooling, chromospheric_evaporation, large_scale_flux_transport, particle_acceleration, exotic_energy_release, plasmoid_formation, kelvin_helmholtz_instability, compressional_heating, upward_propagation, small_scale_dynamo, braiding_thinning, shock_dissipation, magnetic_relaxation, interchange_reconnection, turbulent_dissipation, flux_emergence, parametric_decay_instability, wave_pressure, ohmic_dissipation, kinetic_instability, mode_conversion, magnetic_force_acceleration, flux_tube_interaction, landau_damping, thermal_pressure_acceleration, ion_cyclotron_resonance

Process vocabulary definitions:
# node = <form>@<layer>（form と layer がどちらもあれば、どの組でもよい）

## layer
- subsurface: subsurface (convection zone)
- photosphere: photosphere
- chromosphere: chromosphere (cool, partially ionized plasma)
- transition_region: transition region
- corona: corona
- solar_wind: solar wind / heliosphere

## form
- convective_ke: convective kinetic energy
- vortex_flow_ke: vortex / swirl flow kinetic energy
- p_mode_oscillation: p-mode / global oscillation energy
- global_flow_ke: large-scale flow kinetic energy (differential rotation, meridional flow)
- magnetic_energy: magnetic energy (magnetic flux, near-potential)
- magnetic_free_energy: magnetic free energy (stress, current sheet, twist)
- alfven_wave: Alfvén wave
- kinetic_alfven_wave: kinetic Alfvén wave (KAW)
- ion_cyclotron_wave: ion cyclotron wave (high-frequency wave)
- kink_wave: kink wave (transverse wave)
- sausage_wave: sausage wave
- acoustic_wave: acoustic wave
- slow_wave: slow magnetoacoustic wave
- fast_wave: fast magnetoacoustic wave
- gravity_wave: internal gravity wave (acoustic-gravity wave)
- kinetic_plasma_wave: kinetic plasma wave (ion acoustic, lower hybrid, whistler, drift, Langmuir)
- bulk_flow_ke: bulk flow kinetic energy and mass (jet, spicule, upflow)
- solar_wind_bulk_ke: solar wind bulk kinetic energy
- thermal_energy: thermal energy (heating)
- nonthermal_particles: non-thermal particles (beams, suprathermal tails)
- radiation: radiation
- gravitational_energy: gravitational potential energy
- exotic_energy: exotic energy source (axion, dark matter, neutron, accretion)
- wave_unspecified: MHD wave / wave (type unspecified)

## arrow（id: 名前 — 定義）
- wave_excitation: wave excitation (driving by flows / oscillations) — 流れ・振動が波を励起すること（footpoint の揺さぶり、overshoot、overstable oscillation、p-mode の leakage）。AC の注入の始まり。
- footpoint_stressing: footpoint stressing (shear / twist / helicity injection) — footpoint の遅い運動（shear・回転）が磁場に仕事をして free energy を蓄えること。helicity injection、Poynting flux の DC の成分。光球の運動がコロナの磁場に歪みを溜める、層をまたぐ矢印。
- small_scale_dynamo: small-scale dynamo — 対流の運動が internetwork の小さな磁場を作り直すこと（local dynamo・α effect）。
- magnetic_reconnection: magnetic reconnection — 磁力線がつなぎ替わって free energy を熱・流れ（jet）・粒子・波に変えること。null point・separator・QSL・tether-cutting・component reconnection を含む。interchange reconnection は別の矢印。
- interchange_reconnection: interchange reconnection — 閉じた loop と開いた磁場の間の reconnection。閉じた領域の質量・エネルギーを開いた磁場へ渡す（場所の矢印でもある）。閉 → 開の受け渡しで、コロナから太陽風へ層をまたぐ。
- eruption: eruption (minifilament / flux rope) — flux rope・minifilament が不安定になって噴き出し、free energy を流れに変えること（breakout を含む）。
- mode_conversion: mode conversion / mode coupling — 波の種類が変わること（β ≈ 1 の equipartition layer での変換、Hall 電流による変換、非線形の結合）。
- resonant_absorption: resonant absorption — 不均一な境界層で kink wave などが局所の Alfvén wave と共鳴してエネルギーを移すこと（cusp resonance・critical layer での吸収を含む）。
- parametric_decay_instability: parametric decay instability (PDI) — Alfvén wave が acoustic（slow）wave と逆向きの Alfvén wave に崩れること。modulational instability・parametric amplification も近い。
- turbulent_dissipation: turbulent dissipation (turbulent heating) — turbulence の散逸スケールで揺らぎのエネルギーが熱になること（turbulent heating）。cascade（スケールの移り）は turbulent_cascade の arrow。
- ion_cyclotron_resonance: ion cyclotron resonance — 高周波の波がイオンの gyration と共鳴して、イオンを（選択的・垂直方向に）加熱すること。
- landau_damping: Landau damping / collisionless damping — 波と粒子の速度の共鳴による減衰（Landau・Barnes（transit-time）damping）。
- kelvin_helmholtz_instability: Kelvin-Helmholtz / shear-flow instability — velocity shear の instability で渦と turbulence ができること（TWIKH、negative energy wave の不安定、upflow のある flux tube の不安定を含む）。
- ion_neutral_damping: ion-neutral damping / ambipolar diffusion — partially ionized plasma で、イオンと中性の摩擦（ambipolar diffusion・Pedersen 電流・Cowling resistivity）が波や電流を熱に変えること。
- ohmic_dissipation: Ohmic / resistive / viscous dissipation — 電流の抵抗（Joule・anomalous resistivity・hyperdiffusion）と粘性（compressive viscosity）による散逸。
- kinetic_instability: kinetic / plasma instability — two-stream・Farley-Buneman・Hall・filamentation・heat-flux などの instability で粒子・電流のエネルギーが波や熱に移ること。
- shock_dissipation: shock formation and dissipation — 波が steepening して shock になり、熱に散逸する、または spicule などの物質を押し上げること。
- wave_pressure: wave pressure / ponderomotive force — 散逸を伴わずに、波の圧力・運動量で流れを加速する、またはイオンを選り分けること（FIP fractionation の ponderomotive model）。
- thermal_pressure_acceleration: thermal pressure acceleration — 加熱で上がったガス圧の勾配が太陽風を加速すること（Parker 型）。加熱 → 加速の二段の後段。
- particle_acceleration: particle acceleration — 電場（reconnection・double layer・ambipolar electric field・平行電場）や波で粒子を加速すること。
- beam_heating: beam (collisional) heating — electron beam などの non-thermal particles が衝突で周りを加熱すること。
- chromospheric_evaporation: chromospheric evaporation — 上から入った熱（conduction）や beam で彩層が加熱され、物質がコロナへ upflow として上がること。彩層の物質が遷移層・コロナの層へ移る、層をまたぐ矢印。
- radiative_cooling: radiative cooling — 熱が放射で出ていくこと。加熱の痕跡を消す縮退の出口でもある。
- radiative_absorption: radiative absorption / radiation pressure — 光球の放射・太陽光が吸収されて加熱する、または放射圧で物質を押すこと（electron-neutral collision での吸収、Lyα の放射圧）。
- compressional_heating: compressional / adiabatic heating — 流れ・pinch・magnetic piston による圧縮で断熱的に加熱すること。
- magnetic_force_acceleration: Lorentz / diamagnetic force acceleration — J × B 力・diamagnetic force で物質を持ち上げる・加速すること（ねじれたループのほどけ、diamagnetic plasmoid、Pikel'ner の磁気の袋、閉じた磁場の膨張）。
- electrodynamic_coupling: electrodynamic coupling (circuit, thermoelectric, induced electric field) — 光球とコロナを電気回路として結ぶ像（LRC 共鳴、unipolar induction、thermoelectric 力、誘導電場、convection electric field、振動電場）。
- pumping: magnetic / ionization pumping — 磁場の勾配の変動（magnetic gradient pumping）や電離の変動（ionization pumping）で粒子・物質にエネルギーを渡すこと。
- thermal_instability: thermal instability / thermal non-equilibrium — 加熱と放射の釣り合いが崩れて凝縮・物質の出入りが起きること（coronal rain、電離の thermal instability、電離層の変化）。コロナの thermal_energy が凝縮して chromosphere の層のプラズマ（coronal rain）になる、層をまたぐ矢印。
- gravitational_release: gravitational energy release — prominence の落下・streamer の核の沈降で位置エネルギーを波・流れ・磁場の歪みに渡すこと。
- exotic_energy_release: exotic energy release — axion の radiative decay、dark matter の衝突・対消滅、neutron の崩壊などで熱・放射を出すこと。
- upward_propagation: upward propagation / transmission (energy flux) — 波（AC）や磁場の歪み（DC）のエネルギーが上へ伝わる・transition region を透過すること。Poynting flux はこの矢印の量。層をまたぐ矢印（下の層 → 上の層、同じ form）。
- wave_reflection: wave reflection — 波が密度・Alfvén speed の勾配で反射すること（resonant cavity・閉じ込めを含む）。逆向きの波を作って turbulence の引き金になる。層をまたぐ矢印（上の層 → 下の層、同じ form）。
- mass_energy_advection: mass and energy advection (mass supply, enthalpy flux) — 流れが物質と熱（enthalpy）を上へ運ぶこと（spicule・jet によるコロナへの mass supply、siphon flow）。層をまたぐ矢印（彩層・遷移層 → コロナ・太陽風）。
- thermal_conduction: thermal conduction — 熱が conduction（heat flux）で上下に運ばれること。層をまたぐ矢印（コロナ → 遷移層・彩層、外向きは太陽風）。
- flux_emergence: flux emergence — 光球の下から新しい magnetic flux が出てくること（ephemeral region・Ω loop を含む）。既にある磁場と押し合って free energy を作る。層をまたぐ矢印（subsurface → 光球より上）。
- flux_cancellation: flux cancellation / convergence — 逆極性の flux が近づいて消えること。近づける運動（場所の移り）と、境界に free energy を集める（形の移り）の両面がある。
- flux_tube_interaction: flux tube / loop interaction (collision, coalescence) — flux tube・電流ループどうしが近づき、衝突・合体・すれ違う（flyby）こと。
- large_scale_flux_transport: large-scale flux transport — differential rotation・meridional flow で open flux の位置が変わること。
- velocity_filtration: velocity filtration — non-Maxwellian な分布の粒子のうち速いものだけが重力に打ち勝って上に届き、上ほど高温に見えること（波の注入なし）。
- turbulent_cascade: turbulent cascade — 揺らぎのエネルギーが注入のスケールから散逸のスケールへ移ること（逆向きの波の相互作用、uniturbulence を含む）。
- phase_mixing: phase mixing — 隣の磁力線と位相がずれて横方向の勾配が細かくなり、散逸が効くようになること。
- braiding_thinning: braiding / current sheet formation — footpoint の運動で磁力線が編まれ、電流が薄い current sheet に集まること（tangling・tectonics、tangential discontinuity）。
- plasmoid_formation: tearing / plasmoid formation — current sheet が tearing で割れて plasmoid ができ、reconnection が速く・細かくなること。
- magnetic_relaxation: magnetic relaxation / helicity condensation — Taylor relaxation・helicity condensation のように、小さなスケールの歪みが大きなスケールへ集まること（helicity barrier を含む）。
