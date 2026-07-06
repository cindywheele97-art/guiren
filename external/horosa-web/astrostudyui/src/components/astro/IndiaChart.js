import { Component } from 'react';
import { Row, Col, Tabs, Select } from 'antd';
import AstroChartMain from './AstroChartMain';
import request from '../../utils/request';
import * as Constants from '../../utils/constants';
import { randomStr, } from '../../utils/helper';
import styles from '../../css/styles.less';

function fieldsToParams(fields){
	const params = {
		date: fields.date.value.format('YYYY/MM/DD'),
		time: fields.time.value.format('HH:mm:ss'),
		ad: fields.ad.value,
		zone: fields.zone.value,
		lat: fields.lat.value,
		lon: fields.lon.value,
		gpsLat: fields.gpsLat.value,
		gpsLon: fields.gpsLon.value,
		hsys: fields.hsys.value === 0 || fields.hsys.value === 5 ? fields.hsys.value : 0,
		zodiacal: 1,
		tradition: fields.tradition.value,
		strongRecption: fields.strongRecption.value,
		simpleAsp: fields.simpleAsp.value,
		virtualPointReceiveAsp: fields.virtualPointReceiveAsp.value,
		predictive: 0,
		name: fields.name.value,
		pos: fields.pos.value,
	};

	if(fields.chartnum){
		params.chartnum = fields.chartnum.value;
	}

	return params;
}

class IndiaChart extends Component{
	constructor(props) {
		super(props);
		this.state = {
			chartObj: null,
		};

		this.requestChart = this.requestChart.bind(this);
		this.genParams = this.genParams.bind(this);
		this.onFieldsChange = this.onFieldsChange.bind(this);
		this.requestChartObj = this.requestChartObj.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				this.requestChartObj(fields);
			};
		}

	}

	async requestChart(params){
		const data = await request(`${Constants.ServerRoot}/india/chart`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		const st = {
			chartObj: result,
		};

		this.setState(st);
	}

	requestChartObj(fields){
		let params = null;
		if(fields){
			params = fieldsToParams(fields);
			if(params.chartnum === undefined || params.chartnum === null){
				params.chartnum = 1;
			}
		}else{
			params = this.genParams();
		}
		this.requestChart(params);
	}

	genParams(){
		let fields = this.props.fields;
		let params = fieldsToParams(fields);
		if(this.props.chartnum){
			params.chartnum = this.props.chartnum;
		}
		return params;
	}

	onFieldsChange(values){
		if(this.props.onChange){
			this.props.onChange(values);
		}		
	}

	render(){
		let fields = this.props.fields;
		let chartObj = this.state.chartObj;
		let height = this.props.height ? this.props.height : 760;

		return (
			<div>
				<AstroChartMain 
					value={chartObj} 
					onChange={this.onFieldsChange}
					fields={fields} 
					hidezodiacal={1}
					hidehsys={1}
					indiahsys={1}
					height={height} 
					chartDisplay={this.props.chartDisplay}
					planetDisplay={this.props.planetDisplay}
					lotsDisplay={this.props.lotsDisplay}
				/>
			</div>
		);
	}
}

export default IndiaChart;
