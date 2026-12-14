// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace PcmHacking
{
    static class Program
    {
        /// <summary>
        /// The main entry point for the application.
        /// </summary>
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
#if OFFLINE_SIMULATION
            Configuration.Settings.LogDirectory = System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "SimulationLogs");
            System.IO.Directory.CreateDirectory(Configuration.Settings.LogDirectory);
            Configuration.Settings.ViewAuxiliaryBus = false;
            Configuration.Settings.AutoStartLogging = false;
#endif
            MainForm form = new MainForm();
#if OFFLINE_SIMULATION
            form.Shown += (sender, args) => form.InitializeOfflineSimulation();
#endif
            Application.Run(form);
        }
    }
}
