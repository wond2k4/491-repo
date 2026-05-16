import pandas as pd
import matplotlib.pyplot as plt
import os

def plot_scheduler_graphs(schedulers=['RR', 'BET', 'MT', 'PF']):
    """
    Reads the output CSVs for multiple schedulers and generates two combined 
    line charts (bits sent and RBs sent) for each available scheduler.
    Ignores schedulers whose CSV output files are missing.
    """
    bits_data = {}
    rbs_data = {}
    out_dir = "graphing"

    for scheduler in schedulers:
        bits_file = os.path.join(out_dir, f"{scheduler}_bits_sent.csv")
        rbs_file = os.path.join(out_dir, f"{scheduler}_rbs_sent.csv")

        if os.path.exists(bits_file):
            print(f"Loading {bits_file}...")
            df_bits = pd.read_csv(bits_file)
            # Pivot table to make X-axis 'time', Y-axis 'bits_sent', and separate lines per 'ue_id'
            bits_data[scheduler] = df_bits.pivot(index='time', columns='ue_id', values='number_of_bits_sent')
        else:
            print(f"Skipping {bits_file} (not found).")

        if os.path.exists(rbs_file):
            print(f"Loading {rbs_file}...")
            df_rbs = pd.read_csv(rbs_file)
            rbs_data[scheduler] = df_rbs.pivot(index='time', columns='ue_id', values='number_of_ues_sent')
        else:
            print(f"Skipping {rbs_file} (not found).")

    # Plot 1: Number of Bits Sent per UE over time
    for scheduler, data in bits_data.items():
        plt.figure(figsize=(12, 6))
        for ue_col in data.columns:
            plt.plot(data.index, data[ue_col], label=f'UE {ue_col}')
        plt.title(f'[{scheduler}] Number of Bits Sent per UE Over Time')
        plt.xlabel('Time')
        plt.ylabel('Number of Bits Sent')
        plt.legend(title='UE ID', bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.grid(True)
        plt.tight_layout()
        out_name = os.path.join(out_dir, f"{scheduler}_bits_sent_graph.png")
        plt.savefig(out_name)
        print(f"Saved graph: {out_name}")
        plt.close()

    # Plot 2: Number of RBs Sent per UE over time
    for scheduler, data in rbs_data.items():
        plt.figure(figsize=(12, 6))
        for ue_col in data.columns:
            plt.plot(data.index, data[ue_col], label=f'UE {ue_col}')
        plt.title(f'[{scheduler}] Number of RBs Sent per UE Over Time')
        plt.xlabel('Time')
        plt.ylabel('Number of RBs Sent')
        plt.legend(title='UE ID', bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.grid(True)
        plt.tight_layout()
        out_name = os.path.join(out_dir, f"{scheduler}_rbs_sent_graph.png")
        plt.savefig(out_name)
        print(f"Saved graph: {out_name}")
        plt.close()

if __name__ == "__main__":
    plot_scheduler_graphs()